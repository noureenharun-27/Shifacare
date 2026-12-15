from datetime import datetime,timedelta,time
from ..modules.clock import clinic_now

def doctor_hours(connection,doctor_id,day):
    return connection.execute('SELECT start_time,end_time FROM doctor_hours WHERE doctor_id=? AND weekday=?',(doctor_id,day.isoweekday())).fetchone()

def generate_slots(connection,doctor_id,day):
    hours=doctor_hours(connection,doctor_id,day)
    if not hours or day.weekday()>4:return []
    start=datetime.combine(day,time.fromisoformat(hours['start_time']))
    end=datetime.combine(day,time.fromisoformat(hours['end_time']))
    result=[]
    while start+timedelta(minutes=30)<=end:
        if start>=clinic_now().replace(tzinfo=None):
            value=start.isoformat(timespec='minutes')
            if not connection.execute("SELECT 1 FROM appointments WHERE doctor_id=? AND start_at=? AND status='BOOKED'",(doctor_id,value)).fetchone():result.append(value)
        start+=timedelta(minutes=30)
    return result

def nearest_slots(connection,doctor_id,day,count=5):
    result=[]
    for offset in range(15):
        for value in generate_slots(connection,doctor_id,day+timedelta(days=offset)):
            result.append(value)
            if len(result)>=count:return result
    return result
