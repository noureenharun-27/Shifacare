from app.modules import ai
from app.modules.db import init_db,connect,seed
from app.main import doctors,appts,slots,nearest,propose
class Response:
 def __init__(self,status,data):self.status_code=status;self.data=data
 def raise_for_status(self):
  if self.status_code>=400:raise RuntimeError('bad status')
 def json(self):return self.data

def msg(content=None,calls=None):return {'choices':[{'message':{'content':content,'tool_calls':calls or []}}]}
def test_fake_mode_no_provider(monkeypatch):
 monkeypatch.setenv('AI_PROVIDER','fake');c=connect();assert ai.run(c,'bilal@shifacare.example','hi',{}) is None;c.close()
def test_openrouter_tool_call_round(monkeypatch):
 init_db();seed();monkeypatch.setenv('AI_PROVIDER','auto');monkeypatch.setenv('OPENROUTER_API_KEY','or-key');monkeypatch.setenv('OPENROUTER_MODEL','model-test');monkeypatch.delenv('GROQ_API_KEY',raising=False)
 responses=[Response(200,msg(calls=[{'id':'call-1','function':{'name':'get_available_slots','arguments':'{"doctor":"nadia","date":"2026-12-18"}'}}])),Response(200,msg('Friday has open times.'))]
 monkeypatch.setattr(ai.httpx,'post',lambda *a,**k:responses.pop(0));c=connect();r=ai.run(c,'bilal@shifacare.example','Can I come Friday?',{'doctors':doctors,'appointments':appts,'slots':slots,'nearest':nearest,'propose':propose});c.close()
 assert r['reply']=='Friday has open times.' and '2026-12-18' in r['progress']
def test_openrouter_429_falls_back_to_groq(monkeypatch):
 monkeypatch.setenv('AI_PROVIDER','auto');monkeypatch.setenv('OPENROUTER_API_KEY','or-key');monkeypatch.setenv('OPENROUTER_MODEL','model-or');monkeypatch.setenv('GROQ_API_KEY','groq-key');monkeypatch.setenv('GROQ_MODEL','model-groq')
 calls=[]
 def post(url,**kwargs):
  calls.append(url)
  return Response(429,{}) if 'openrouter' in url else Response(200,msg('Backup response.'))
 monkeypatch.setattr(ai.httpx,'post',post);c=connect();r=ai.run(c,'bilal@shifacare.example','hello',{'doctors':doctors,'appointments':appts,'slots':slots,'nearest':nearest,'propose':propose});c.close()
 assert r['reply']=='Backup response.' and r['provider_note']=='Backup AI in use' and len(calls)==2
