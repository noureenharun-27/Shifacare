import secrets
from datetime import datetime,timedelta

def new_session_id():
    return secrets.token_hex(32)

def session_expiry():
    return (datetime.now()+timedelta(hours=8)).isoformat()
