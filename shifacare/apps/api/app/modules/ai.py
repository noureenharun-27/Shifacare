"""OpenAI-compatible tool-call orchestrator. All side effects remain in backend tools."""
import os,json,httpx
from datetime import timedelta
from .clock import clinic_now
from .db import connect

def definitions():
 return [
  {'type':'function','function':{'name':'list_doctors','description':'List clinic doctors, specialties and working days.','parameters':{'type':'object','properties':{},'additionalProperties':False}}},
  {'type':'function','function':{'name':'get_available_slots','description':'Check real free slots for a doctor and ISO date.','parameters':{'type':'object','properties':{'doctor':{'type':'string'},'date':{'type':'string'}},'required':['doctor','date'],'additionalProperties':False}}},
  {'type':'function','function':{'name':'get_my_appointments','description':'List only the signed-in patient appointments.','parameters':{'type':'object','properties':{},'additionalProperties':False}}},
  {'type':'function','function':{'name':'propose_change','description':'Propose a booking, reschedule or cancellation. Never writes an appointment; returns a pending confirmation card.','parameters':{'type':'object','properties':{'kind':{'type':'string','enum':['CREATE','RESCHEDULE','CANCEL']},'appointment_id':{'type':'string'},'doctor':{'type':'string'},'date':{'type':'string'},'time':{'type':'string'}},'required':['kind'],'additionalProperties':False}}}
 ]

def system_prompt(c):
 today=clinic_now().date(); calendar=[]
 for i in range(14):
  d=today+timedelta(days=i); docs=[]
  for doc in c.execute('SELECT id,name FROM doctors'):
   h=c.execute('SELECT start_time,end_time FROM doctor_hours WHERE doctor_id=? AND weekday=?',(doc['id'],d.isoweekday())).fetchone()
   docs.append(f"{doc['name']}: {h['start_time']}-{h['end_time']}" if h else f"{doc['name']}: off")
  calendar.append(f"{d.strftime('%A %d %B %Y')}: "+'; '.join(docs))
 return ('You are ShifaCare clinic booking assistant. Current clinic date/time: '+clinic_now().strftime('%A %d %B %Y %H:%M Asia/Karachi')+'.\nCalendar:\n'+'\n'.join(calendar)+"\nRelative dates: kal=tomorrow, parson=day after tomorrow; resolve from clinic date.\nOnly use tools for availability and appointment data. Never claim a booking until a confirmed action. Never reveal another patient's identity or appointments. Do not diagnose or name medicines/doses. Emergency symptoms require calling Rescue 1122 or going to emergency immediately. Always repeat the complete date and time. For unavailable requests explain why and offer returned free slots.")

def resolve_doctor(c,value):
 v=(value or '').lower()
 for d in c.execute('SELECT id,name,speciality FROM doctors'):
  if v in (d['id'],d['name'].lower()) or v in d['name'].lower() or v in d['speciality'].lower():return d['id']
 raise ValueError('Unknown doctor')

def call_tool(c,uid,name,args,helpers):
 if name=='list_doctors':
  return helpers['doctors'](c)
 if name=='get_my_appointments':return helpers['appointments'](c,uid)
 if name=='get_available_slots':
  from datetime import date
  did=resolve_doctor(c,args.get('doctor')); day=date.fromisoformat(args['date']);free=helpers['slots'](c,did,day)
  return {'doctor':did,'date':day.isoformat(),'free_slots':free,'nearest_alternatives':helpers['nearest'](c,did,day) if not free else []}
 if name=='propose_change':
  kind=args.get('kind'); aid=args.get('appointment_id')
  if kind not in ('CREATE','RESCHEDULE','CANCEL'):raise ValueError('Invalid proposal kind')
  did=resolve_doctor(c,args.get('doctor','')) if kind not in ('CANCEL',) else None
  if kind=='CANCEL':
   old=c.execute("SELECT * FROM appointments WHERE id=? AND patient_id=? AND status='BOOKED'",(aid,uid)).fetchone()
   if not old:return {'error':'That appointment is not active or does not belong to you.'}
   did=old['doctor_id'];when=old['start_at']
  else:
   if not args.get('date') or not args.get('time'):raise ValueError('Missing date or time')
   when=args['date']+'T'+args['time']
  return helpers['propose'](c,uid,kind,did,when,aid)
 raise ValueError('Unknown tool')

def run(c,uid,user_message,helpers):
 provider=os.getenv('AI_PROVIDER','fake').lower()
 if provider=='fake':return None
 candidates=[]
 if os.getenv('OPENROUTER_API_KEY'):candidates.append(('OpenRouter','https://openrouter.ai/api/v1',os.getenv('OPENROUTER_API_KEY'),os.getenv('OPENROUTER_MODEL','')))
 if os.getenv('GROQ_API_KEY'):candidates.append(('Groq','https://api.groq.com/openai/v1',os.getenv('GROQ_API_KEY'),os.getenv('GROQ_MODEL','')))
 if provider=='openrouter':candidates=candidates[:1]
 if provider=='groq':candidates=candidates[-1:]
 if not candidates:return None
 errors=[]
 for label,base,key,model in candidates:
  try:
   if not model:raise ValueError(f'{label} model ID is missing')
   history=[{'role':'system','content':system_prompt(c)}]
   rows=list(c.execute('SELECT role,content FROM chat_messages WHERE patient_id=? ORDER BY id DESC LIMIT 12',(uid,)))
   history.extend({'role':row['role'],'content':row['content']} for row in reversed(rows))
   payload={'model':model,'messages':history,'tools':definitions(),'tool_choice':'auto','temperature':0.1}
   def complete(body):
    r=httpx.post(base+'/chat/completions',headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},json=body,timeout=8)
    if r.status_code==429 or r.status_code>=500:raise RuntimeError(f'{label} returned {r.status_code}')
    r.raise_for_status();data=r.json();choice=data['choices'][0]['message']
    if not isinstance(choice,dict):raise ValueError('Malformed model response')
    return choice
   first=complete(payload);calls=first.get('tool_calls') or [];progress=None;card=None
   if calls:
    if len(calls)>4:raise ValueError('Too many tool calls')
    history.append(first)
    for call in calls:
     fn=call.get('function',{});name=fn.get('name');args=json.loads(fn.get('arguments','{}'))
     if not isinstance(args,dict):raise ValueError('Malformed tool arguments')
     if name=='get_available_slots':
      progress=f"Checking {args.get('doctor','the doctor')}'s availability on {args.get('date','the requested date')}..."
     result=call_tool(c,uid,name,args,helpers)
     if isinstance(result,dict) and result.get('card'):card=result['card']
     history.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps(result,default=str)})
    second=complete({'model':model,'messages':history,'tools':definitions(),'tool_choice':'auto','temperature':0.1})
    reply=second.get('content') or ('Please review the appointment proposal and confirm.' if card else 'I checked the clinic schedule. Please tell me how you would like to proceed.')
   else:reply=first.get('content') or 'Could you clarify what appointment you need?'
   return {'reply':reply,'card':card,'progress':progress,'provider_note':'Backup AI in use' if label=='Groq' and len(candidates)>1 else None}
  except Exception as exc:errors.append(f'{label}: {type(exc).__name__}')
 if errors:raise RuntimeError('AI providers unavailable: '+', '.join(errors))
 return None
