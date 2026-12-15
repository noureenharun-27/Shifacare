import sqlite3, os
from pathlib import Path
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from .clock import clinic_now
ROOT=Path(__file__).resolve().parents[2]
DB_PATH=Path(os.getenv('DATABASE_PATH') or (ROOT/'shifacare.db'))
ph=PasswordHasher()
DUMMY_HASH=ph.hash('constant-time-dummy-password')
DOCTORS=[('nadia','Dr. Nadia Rehman','General Physician','nadia@shifacare.example'),('kashif','Dr. Kashif Mir','Dentist','kashif@shifacare.example'),('amna','Dr. Amna Farooq','Paediatrician','amna@shifacare.example')]
USERS=[('reception@shifacare.example','Reception','reception')]+[(e,n,'patient') for e,n in [('bilal@shifacare.example','Bilal Hassan'),('usama@shifacare.example','Usama Tariq'),('rabia@shifacare.example','Rabia Anwar'),('hira@shifacare.example','Hira Siddiqui')]]+[(e,n,'doctor') for e,n in [('nadia@shifacare.example','Dr. Nadia Rehman'),('kashif@shifacare.example','Dr. Kashif Mir'),('amna@shifacare.example','Dr. Amna Farooq')]]
def connect():
 c=sqlite3.connect(DB_PATH,timeout=10,check_same_thread=False); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); c.execute('PRAGMA journal_mode=WAL'); return c
def init_db():
 DB_PATH.parent.mkdir(parents=True,exist_ok=True); c=connect()
 c.executescript('''CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,name TEXT NOT NULL,role TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),expires_at TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS doctors(id TEXT PRIMARY KEY,name TEXT,speciality TEXT,user_id TEXT);
 CREATE TABLE IF NOT EXISTS doctor_hours(id INTEGER PRIMARY KEY,doctor_id TEXT,weekday INTEGER,start_time TEXT,end_time TEXT);
 CREATE TABLE IF NOT EXISTS appointments(id TEXT PRIMARY KEY,doctor_id TEXT,patient_id TEXT,start_at TEXT,status TEXT,reason TEXT,booked_for TEXT,created_at TEXT);
 CREATE UNIQUE INDEX IF NOT EXISTS uniq_booked_slot ON appointments(doctor_id,start_at) WHERE status='BOOKED';
 CREATE TABLE IF NOT EXISTS pending_actions(id TEXT PRIMARY KEY,patient_id TEXT,kind TEXT,appointment_id TEXT,doctor_id TEXT,new_start_at TEXT,status TEXT,expires_at TEXT,result_json TEXT);
 CREATE TABLE IF NOT EXISTS chat_messages(id INTEGER PRIMARY KEY AUTOINCREMENT,patient_id TEXT,role TEXT,content TEXT,card_json TEXT,created_at TEXT);
 CREATE TABLE IF NOT EXISTS change_log(id INTEGER PRIMARY KEY AUTOINCREMENT,appointment_id TEXT,action TEXT,old_start_at TEXT,new_start_at TEXT,by_user_id TEXT,at TEXT);''')
 needs_seed=c.execute('SELECT COUNT(*) FROM users').fetchone()[0]==0
 for email,name,role in USERS:
  c.execute('INSERT OR IGNORE INTO users VALUES(?,?,?,?,?)',(email,email,ph.hash('Demo123!'),name,role))
 for did,name,spec,email in DOCTORS:
  c.execute('INSERT OR IGNORE INTO doctors VALUES(?,?,?,?)',(did,name,spec,email))
 hours={'nadia':[(i,'10:00','13:00') for i in range(1,6)],'kashif':[(i,'15:00','18:00') for i in (1,3,5)],'amna':[(i,'11:00','14:00') for i in (2,4)]}
 for did,rows in hours.items():
  for wd,st,en in rows: c.execute('INSERT OR IGNORE INTO doctor_hours(doctor_id,weekday,start_time,end_time) VALUES(?,?,?,?)',(did,wd,st,en))
 c.commit()
 if needs_seed:seed(c)
 c.close()
def seed(c=None):
 own=c is None; c=c or connect(); c.execute('BEGIN IMMEDIATE')
 c.execute('DELETE FROM appointments'); c.execute('DELETE FROM pending_actions'); c.execute('DELETE FROM chat_messages'); c.execute('DELETE FROM change_log')
 for pid,did,dt,reason,booked in [('bilal@shifacare.example','nadia','2026-12-17T11:00','Consultation','self'),('usama@shifacare.example','kashif','2026-12-16T16:00','Dental consultation','self'),('rabia@shifacare.example','amna','2026-12-17T11:00','Child consultation','child')]:
  import uuid
  c.execute('INSERT INTO appointments VALUES(?,?,?,?,?,?,?,?)',(str(uuid.uuid4()),did,pid,dt,'BOOKED',reason,booked,clinic_now().isoformat(timespec='minutes')))
 c.commit()
 if own:c.close()
