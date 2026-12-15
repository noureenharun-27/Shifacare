from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
import os
TZ=ZoneInfo('Asia/Karachi')
def clinic_now():
    d=os.getenv('CLINIC_TODAY','2026-12-15')
    return datetime.combine(date.fromisoformat(d),time(9,0),TZ)
def resolve_date(text:str):
    s=text.lower(); today=clinic_now().date()
    if 'day after tomorrow' in s or 'parson' in s: return today+timedelta(days=2)
    if 'tomorrow' in s or 'kal' in s: return today+timedelta(days=1)
    if 'today' in s or 'aaj' in s: return today
    days={'monday':0,'mon':0,'tuesday':1,'tue':1,'wednesday':2,'wed':2,'thursday':3,'thu':3,'friday':4,'fri':4,'saturday':5,'sat':5,'sunday':6,'sun':6}
    for k,v in days.items():
        if k in s:
            delta=(v-today.weekday())%7
            if delta==0 or 'next' in s or 'agle' in s: delta=delta or 7
            return today+timedelta(days=delta)
    return None
def full(dt): return dt.strftime('%A %d %B %Y at %H:%M')
def short(dt): return dt.strftime('%a %d %b %Y %H:%M')
