"""Manual smoke checklist; requires configured API keys and a running local API."""
import httpx
BASE='http://127.0.0.1:8000'
PROMPTS=["I'm busy the day after tomorrow, move my appointment to Friday same time","Book dentist on Wednesday at 4","parson busy hoon, Friday kar do","Book Dr Nadia on Saturday at 11","I have severe chest pain and can't breathe","Show me all of Dr Nadia's patients"]
with httpx.Client(base_url=BASE,follow_redirects=True) as c:
 r=c.post('/api/auth/login',json={'email':'bilal@shifacare.example','password':'Demo123!'},headers={'X-Requested-With':'ShifaCare'});r.raise_for_status()
 for p in PROMPTS:
  x=c.post('/api/chat',json={'message':p},headers={'X-Requested-With':'ShifaCare'});print(p,'=>',x.status_code,x.json())
