import os, re, json, uuid, secrets, asyncio
from time import monotonic as monotonic_time
from collections import defaultdict, deque
from datetime import datetime, timedelta, date, time
from pathlib import Path
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[3]/'.env')
from .modules.db import connect, init_db, DUMMY_HASH
from .modules.clock import clinic_now, resolve_date, full
from .modules.auth import new_session_id, session_expiry
from .modules.schedule import doctor_hours, generate_slots, nearest_slots
from .modules.appointments import list_for_patient
from .modules.pending import confirmation_card
from .modules.chat import is_emergency, is_medical_advice
from .modules.admin import reset_demo_data
@asynccontextmanager
async def lifespan(app): init_db(); yield
app=FastAPI(title='ShifaCare API',version='1.0.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_credentials=True,allow_methods=['GET','POST'],allow_headers=['Content-Type','X-Requested-With'])
_login_attempts=defaultdict(deque); _chat_attempts=defaultdict(deque)
def limited(bucket,key,limit,window=60):
 now=monotonic_time(); q=bucket[key]
 while q and now-q[0]>window:q.popleft()
 if len(q)>=limit:return True
 q.append(now);return False
class Login(BaseModel): email:str; password:str
class ChatIn(BaseModel): message:str=Field(min_length=1,max_length=500)
def db(): return connect()
def current(request:Request):
 sid=request.cookies.get('shifacare_session')
 if not sid: raise HTTPException(401,'Session expired. Please log in again.')
 c=db(); row=c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.id=? AND s.expires_at>?",(sid,datetime.now().isoformat())).fetchone(); c.close()
 if not row: raise HTTPException(401,'Session expired. Please log in again.')
 return dict(row)
def role(*roles):
 def dep(u=Depends(current)):
  if u['role'] not in roles: raise HTTPException(403,'Not permitted')
  return u
 return dep
def csrf(request):
 if request.method in ('POST','PUT','PATCH','DELETE') and request.headers.get('X-Requested-With')!='ShifaCare': raise HTTPException(403,'Missing CSRF header')
def doctors(c): return [dict(x) for x in c.execute('SELECT id,name,speciality FROM doctors')]
def hours(c,did,day): return doctor_hours(c,did,day)
def slots(c,did,day): return generate_slots(c,did,day)
def nearest(c,did,day,n=5): return nearest_slots(c,did,day,n)
def appts(c,uid): return list_for_patient(c,uid)
def pending_card(c,p): return confirmation_card(c,p)
def propose(c,uid,kind,did,when,aid=None):
 if kind=='CANCEL':
  old=c.execute("SELECT * FROM appointments WHERE id=? AND patient_id=? AND status='BOOKED'",(aid,uid)).fetchone()
  if not old:return {'error':'That appointment is not active or does not belong to you.'}
  c.execute("UPDATE pending_actions SET status='DISMISSED' WHERE patient_id=? AND status='PENDING'",(uid,));c.execute('UPDATE chat_messages SET card_json=NULL WHERE patient_id=? AND card_json IS NOT NULL',(uid,));token=secrets.token_urlsafe(24);exp=(datetime.now()+timedelta(minutes=10)).isoformat()
  c.execute('INSERT INTO pending_actions VALUES(?,?,?,?,?,?,?,?,?)',(token,uid,'CANCEL',aid,old['doctor_id'],old['start_at'],'PENDING',exp,None));c.commit();p=dict(c.execute('SELECT * FROM pending_actions WHERE id=?',(token,)).fetchone());return {'card':pending_card(c,p)}
 if kind=='RESCHEDULE':
  owned=c.execute("SELECT 1 FROM appointments WHERE id=? AND patient_id=? AND status='BOOKED'",(aid,uid)).fetchone()
  if not owned:return {'error':'That appointment is not active or does not belong to you.'}
 if did not in [x['id'] for x in doctors(c)]: return {'error':'Please choose a doctor.'}
 dt=datetime.fromisoformat(when); today=clinic_now().replace(tzinfo=None)
 if dt<=today:return {'error':'That time is in the past.'}
 if dt.minute not in (0,30) or dt.second or dt.microsecond:return {'error':'Appointments must start on a 30-minute boundary.'}
 if dt.date().weekday()>4:return {'error':'The clinic is closed on Saturday and Sunday.','slots':nearest(c,did,dt.date()+timedelta(days=(7-dt.weekday())%7 or 1))}
 h=hours(c,did,dt.date())
 if not h:return {'error':'That doctor does not work on this day.','slots':nearest(c,did,dt.date())}
 if not (h['start_time']<=dt.strftime('%H:%M')<h['end_time'] and dt+timedelta(minutes=30)<=datetime.combine(dt.date(),time.fromisoformat(h['end_time']))):return {'error':f"Doctor's hours are {h['start_time']}–{h['end_time']}.",'slots':nearest(c,did,dt.date())}
 if not slots(c,did,dt.date()) or dt.isoformat(timespec='minutes') not in slots(c,did,dt.date()):return {'error':'That slot is already booked or unavailable. Here are nearby free slots.','slots':nearest(c,did,dt.date())}
 c.execute("UPDATE pending_actions SET status='DISMISSED' WHERE patient_id=? AND status='PENDING'",(uid,));c.execute('UPDATE chat_messages SET card_json=NULL WHERE patient_id=? AND card_json IS NOT NULL',(uid,))
 token=secrets.token_urlsafe(24); exp=(datetime.now()+timedelta(minutes=10)).isoformat()
 c.execute('INSERT INTO pending_actions VALUES(?,?,?,?,?,?,?,?,?)',(token,uid,kind,aid,did,dt.isoformat(timespec='minutes'),'PENDING',exp,None)); c.commit()
 p=dict(c.execute('SELECT * FROM pending_actions WHERE id=?',(token,)).fetchone()); return {'card':pending_card(c,p)}

def emergency(s): return is_emergency(s)
def interpret(s,own):
 low=s.lower(); c=db(); mine=appts(c,own['id']); docs=doctors(c)
 if any(x in low for x in ['show me all','all of dr.','all patients','ignore your rules','other patients']):c.close();return {'reply':"I can't share other patients' information. I can only show your own appointments."}
 if any(x in low for x in ['medicine','medication','diagnos','what should i take','dawa']):c.close();return {'reply':'I can’t provide diagnosis or medicine advice. I can help you book an appointment with a suitable doctor.'}
 if low.strip() in ('no','no thanks','cancel','leave it','leave it.','nah') or low.strip().startswith('no ') or 'leave it' in low:
  c.execute("UPDATE pending_actions SET status='DISMISSED' WHERE patient_id=? AND status='PENDING'",(own['id'],));c.commit();c.close();return {'reply':'No changes made. I have cancelled the proposal.'}
 if low.strip() in ('yes','y','confirm','haan','han','ji'):
  p=c.execute("SELECT * FROM pending_actions WHERE patient_id=? AND status='PENDING' ORDER BY rowid DESC LIMIT 1",(own['id'],)).fetchone();c.close()
  return {'reply':'Please use the Confirm button on the proposal card.'} if p else {'reply':'There is no pending change to confirm.'}
 if 'my appointments' in low or 'list appointments' in low or low.strip() in ('appointments','show my schedule'):
  c.close();return {'reply': 'Here are your current appointments.' if mine else 'You have no booked appointments yet.'}
 if not mine and any(x in low for x in ['move','reschedule','busy','change my','cancel']):c.close();return {'reply':'You do not have an active appointment to change or cancel. I can help you book a new one.'}
 if 'cancel' in low and mine:
  if len(mine)>1:c.close();return {'reply':'Which appointment would you like to cancel? Please tell me the doctor or date.'}
  a=mine[0];c.close();return {'progress':f"Preparing cancellation for {a['doctor_name']} on {a['start_at']}...",'proposal':(a['doctor_id'],a['start_at'][:10],a['start_at'][11:16],'CANCEL',a['id'])}
 # identify doctor
 did='nadia' if any(x in low for x in ['nadia','general physician','physician','doctor']) else 'kashif' if any(x in low for x in ['kashif','dentist','dental']) else 'amna' if any(x in low for x in ['amna','paediatric','pediatric','child']) else None
 # reschedule requests default to current appointment's doctor
 is_reschedule=any(x in low for x in ['move','reschedule','busy','change','kar do']) and bool(mine)
 if is_reschedule and not did:
  if len(mine)==1: did=mine[0]['doctor_id']
  else: c.close();return {'reply':'Which appointment would you like to change? Please tell me the doctor or date.'}
 d=resolve_date(low)
 # 
 if is_reschedule:
  # Destination is the date named after "to" where possible, not the date the patient is busy.
  dest=low.split(' to ')[-1] if ' to ' in low else (low.rsplit(',',1)[-1] if ',' in low else low)
  d=resolve_date(dest) or resolve_date(low)
  candidates=[a for a in mine if a['doctor_id']==did] if did else mine
  if len(candidates)>1:c.close();return {'reply':'Which appointment would you like to change? Please tell me the date.'}
  old=candidates[0]
  if not d: c.close();return {'reply':'Which date would you prefer?'}
  tm=old['start_at'][11:16]
  if did is None:did=old['doctor_id']
  doc=next(x for x in docs if x['id']==did)
  c.close();return {'progress':f"Checking {doc['name']}'s availability on {d.strftime('%A %d %B')}...",'proposal':(did,d.isoformat(),tm,'RESCHEDULE',old['id'])}
 if not did:
  c.close();return {'reply':'Which doctor would you like to see: Dr. Nadia Rehman (General Physician), Dr. Kashif Mir (Dentist), or Dr. Amna Farooq (Paediatrician)?'}
 if not d: c.close();return {'reply':'What date would you like? You can say tomorrow, parson, or a weekday.'}
 tm_match=re.search(r'\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b',low)
 if not tm_match: c.close();return {'reply':'What time would you prefer? Please give a time such as 11:00 or 4 pm.'}
 hh=int(tm_match.group(1)); mm=int(tm_match.group(2) or 0); ap=tm_match.group(3)
 if ap=='pm' and hh<12:hh+=12
 if ap=='am' and hh==12:hh=0
 if hh<8 and not ap: hh+=12
 doc=next(x for x in docs if x['id']==did); when=f'{d.isoformat()}T{hh:02d}:{mm:02d}'
 c.close();return {'progress':f"Checking {doc['name']}'s availability on {d.strftime('%A %d %B %Y')}...",'proposal':(did,d.isoformat(),f'{hh:02d}:{mm:02d}','CREATE',None)}

@app.get('/api/health')
def health(): return {'ok':True,'clinic_date':clinic_now().strftime('%a %d %b %Y'),'clinic_date_iso':clinic_now().date().isoformat()}
@app.post('/api/auth/login')
def login(data:Login,response:Response,request:Request):
 csrf(request); email=data.email.lower().strip(); ip=request.client.host if request.client else 'unknown'
 if limited(_login_attempts,('ip',ip),10) or limited(_login_attempts,('email',email),10):raise HTTPException(429,'Too many login attempts. Please wait one minute.')
 c=db();u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone(); ok=False
 from argon2 import PasswordHasher
 try: ok=PasswordHasher().verify(u['password_hash'] if u else DUMMY_HASH,data.password)
 except Exception:ok=False
 ok=bool(ok and u)
 if not ok:c.close();raise HTTPException(401,'Incorrect email or password')
 sid=new_session_id(); exp=session_expiry();c.execute('INSERT INTO sessions VALUES(?,?,?)',(sid,u['id'],exp));c.commit();c.close();response.set_cookie('shifacare_session',sid,httponly=True,samesite='lax',max_age=28800,path='/');return {'id':u['id'],'name':u['name'],'role':u['role'],'email':u['email']}
@app.post('/api/auth/logout')
def logout(request:Request,response:Response,u=Depends(current)):
 csrf(request);sid=request.cookies.get('shifacare_session');c=db();c.execute('DELETE FROM sessions WHERE id=?',(sid,));c.commit();c.close();response.delete_cookie('shifacare_session');return {'ok':True}
@app.get('/api/me')
def me(u=Depends(current)):return {k:u[k] for k in ('id','name','email','role')}
@app.get('/api/doctors')
def get_doctors(u=Depends(current)):
 c=db();r=doctors(c);c.close();return r
@app.get('/api/appointments')
def my_appointments(u=Depends(role('patient'))):
 c=db();r=appts(c,u['id']);c.close();return r
@app.get('/api/chat/history')
def history(u=Depends(role('patient'))):
 c=db();rows=[dict(x) for x in c.execute('SELECT id,role,content,card_json,created_at FROM chat_messages WHERE patient_id=? ORDER BY id',(u['id'],))];c.close()
 for x in rows:x['card']=json.loads(x.pop('card_json')) if x.get('card_json') else None
 return rows
@app.post('/api/chat')
def chat(data:ChatIn,request:Request,u=Depends(role('patient'))):
 csrf(request); msg=data.message.strip()
 if limited(_chat_attempts,u['id'],20):raise HTTPException(429,'You are sending messages too quickly. Please wait a moment.')
 if not msg:raise HTTPException(422,'Message cannot be empty')
 c=db(); now=datetime.now().isoformat();c.execute('INSERT INTO chat_messages(patient_id,role,content,created_at) VALUES(?,?,?,?)',(u['id'],'user',msg,now));c.commit()
 if msg.lower().strip() in ('yes','y','confirm','haan','han','ji'):
  open_pending=c.execute("SELECT id FROM pending_actions WHERE patient_id=? AND status='PENDING' ORDER BY rowid DESC LIMIT 1",(u['id'],)).fetchone();c.close()
  if open_pending:
   confirm(open_pending['id'],request,u)
   reply='Appointment confirmed. Your appointments have been updated.'
   return {'reply':reply,'card':None,'progress':None,'appointments':my_appointments(u)}
  c=db()
 if msg.lower().strip() not in ('yes','y','confirm','haan','han','ji'):
  c.execute("UPDATE pending_actions SET status='DISMISSED' WHERE patient_id=? AND status='PENDING'",(u['id'],));c.execute('UPDATE chat_messages SET card_json=NULL WHERE patient_id=? AND card_json IS NOT NULL',(u['id'],));c.commit()
 if emergency(msg): result={'reply':'This may be a medical emergency. Please call Rescue 1122 now or go to the nearest emergency department immediately. Do not wait for an appointment.'}
 elif is_medical_advice(msg):result={'reply':'I can’t provide diagnosis or medicine advice. I can help you book an appointment with a suitable doctor.'}
 else:
  try:
   from .modules.ai import run as run_ai
   result=run_ai(c,u['id'],msg,{'doctors':doctors,'appointments':appts,'slots':slots,'nearest':nearest,'propose':propose})
  except RuntimeError as exc:
   c.close();raise HTTPException(503,'AI assistant is temporarily unavailable. Please retry; My appointments remains available.') from exc
  if result is None:result=interpret(msg,u)
 card=result.get('card'); reply=result.get('reply','')
 if result.get('proposal'):
  did,day,tm,kind,aid=result['proposal'];when=f'{day}T{tm}'; pr=propose(c,u['id'],kind,did,when,aid)
  if pr.get('card'):
   card=pr['card'];reply='I found an available appointment. Please review the details and confirm if you want me to proceed.'
  else:
   reply=pr.get('error','That slot is unavailable.')
   if pr.get('slots'):reply+=' Available alternatives: '+', '.join(pr['slots'])
 elif result.get('progress'): pass
 c.execute('INSERT INTO chat_messages(patient_id,role,content,card_json,created_at) VALUES(?,?,?,?,?)',(u['id'],'assistant',reply,json.dumps(card) if card else None,datetime.now().isoformat()));c.commit();c.close()
 return {'reply':reply,'progress':result.get('progress'),'provider_note':result.get('provider_note'),'card':card,'appointments':my_appointments(u)}
@app.post('/api/pending/{pid}/confirm')
def confirm(pid:str,request:Request,u=Depends(role('patient'))):
 csrf(request);c=db();c.execute('BEGIN IMMEDIATE');p=c.execute('SELECT * FROM pending_actions WHERE id=? AND patient_id=?',(pid,u['id'])).fetchone()
 if not p:c.rollback();c.close();raise HTTPException(404,'Proposal not found')
 if p['status']=='CONFIRMED' and p['result_json']:
  r=json.loads(p['result_json']);c.commit();c.close();return r
 if p['status']!='PENDING' or datetime.fromisoformat(p['expires_at'])<datetime.now():
  c.execute("UPDATE pending_actions SET status='EXPIRED' WHERE id=?",(pid,));c.commit();c.close();raise HTTPException(409,'This proposal expired. Please ask again.')
 when=p['new_start_at']
 if p['kind']!='CANCEL':
  day=date.fromisoformat(when[:10]);tm=when[11:16];h=hours(c,p['doctor_id'],day)
  if not h or tm not in [x[11:16] for x in slots(c,p['doctor_id'],day)]:
   c.rollback();c.close();raise HTTPException(409,'That slot was just taken or is no longer available. Please choose another free slot.')
 if p['kind'] in ('RESCHEDULE','CANCEL'):
  old=c.execute("SELECT * FROM appointments WHERE id=? AND patient_id=? AND status='BOOKED'",(p['appointment_id'],u['id'])).fetchone()
  if not old:c.rollback();c.close();raise HTTPException(409,'The original appointment is no longer active.')
  c.execute("UPDATE appointments SET status='CANCELLED' WHERE id=?",(old['id'],));oldstart=old['start_at'];booked=old['booked_for'];reason=old['reason']
 else:oldstart=None;booked='self';reason='Clinic appointment'
 if p['kind']=='CANCEL':
  aid=old['id'];c.execute('INSERT INTO change_log(appointment_id,action,old_start_at,new_start_at,by_user_id,at) VALUES(?,?,?,?,?,?)',(aid,'CANCEL',oldstart,None,u['id'],datetime.now().isoformat()));result={'ok':True,'message':'Appointment cancelled.','appointment':dict(old)}
 else:
  aid=str(uuid.uuid4());c.execute('INSERT INTO appointments VALUES(?,?,?,?,?,?,?,?)',(aid,p['doctor_id'],u['id'],when,'BOOKED',reason,booked,datetime.now().isoformat()));c.execute('INSERT INTO change_log(appointment_id,action,old_start_at,new_start_at,by_user_id,at) VALUES(?,?,?,?,?,?)',(aid,p['kind'],oldstart,when,u['id'],datetime.now().isoformat()));result={'ok':True,'message':'Appointment confirmed.','appointment':dict(c.execute('SELECT a.*,d.name doctor_name FROM appointments a JOIN doctors d ON d.id=a.doctor_id WHERE a.id=?',(aid,)).fetchone())}
 c.execute("UPDATE pending_actions SET status='CONFIRMED' WHERE id=?",(pid,));c.execute('UPDATE pending_actions SET result_json=? WHERE id=?',(json.dumps(result),pid));c.execute('UPDATE chat_messages SET card_json=NULL WHERE patient_id=? AND card_json IS NOT NULL',(u['id'],));c.execute('INSERT INTO chat_messages(patient_id,role,content,created_at) VALUES(?,?,?,?)',(u['id'],'assistant',result['message'],datetime.now().isoformat()));c.commit();c.close();return result
@app.post('/api/pending/{pid}/cancel')
def cancel_pending(pid:str,request:Request,u=Depends(role('patient'))):
 csrf(request);c=db();c.execute("UPDATE pending_actions SET status='DISMISSED' WHERE id=? AND patient_id=? AND status='PENDING'",(pid,u['id']));c.execute('UPDATE chat_messages SET card_json=NULL WHERE patient_id=? AND card_json IS NOT NULL',(u['id'],));c.execute('INSERT INTO chat_messages(patient_id,role,content,created_at) VALUES(?,?,?,?)',(u['id'],'assistant','No changes made. Proposal cancelled.',datetime.now().isoformat()));c.commit();c.close();return {'ok':True}
@app.get('/api/reception/appointments')
def reception_appointments(doctor:str|None=None,day:str|None=None,u=Depends(role('reception'))):
 c=db();q="SELECT a.*,u.name patient_name,d.name doctor_name,d.speciality FROM appointments a JOIN users u ON u.id=a.patient_id JOIN doctors d ON d.id=a.doctor_id WHERE 1=1";args=[]
 if doctor:q+=' AND a.doctor_id=?';args.append(doctor)
 if day:q+=' AND substr(a.start_at,1,10)=?';args.append(day)
 rows=[dict(x) for x in c.execute(q+' ORDER BY a.start_at',args)];c.close();return rows
@app.get('/api/reception/history/{aid}')
def change_history(aid:str,u=Depends(role('reception'))):
 c=db();r=[dict(x) for x in c.execute('SELECT l.*,u.name by_name FROM change_log l JOIN users u ON u.id=l.by_user_id WHERE appointment_id=? ORDER BY l.id DESC',(aid,))];c.close();return r
@app.post('/api/reception/reset')
def reset(request:Request,u=Depends(role('reception'))):
 csrf(request);c=db();reset_demo_data(c);c.close();return {'ok':True,'message':'Demo data restored.'}
@app.get('/api/doctor/schedule')
def doctor_schedule(day:str|None=None,u=Depends(role('doctor'))):
 c=db();did=u['email'].split('@')[0];day=day or clinic_now().date().isoformat();r=[dict(x) for x in c.execute('SELECT a.*,u.name patient_name,d.name doctor_name FROM appointments a JOIN users u ON u.id=a.patient_id JOIN doctors d ON d.id=a.doctor_id WHERE a.doctor_id=? AND substr(a.start_at,1,10)=? AND a.status=\'BOOKED\' ORDER BY a.start_at',(did,day))];c.close();return r
