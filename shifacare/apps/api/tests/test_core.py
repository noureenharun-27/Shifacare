import os, tempfile
from datetime import date
from app.modules.clock import resolve_date
from app.modules.db import DB_PATH, init_db, connect, seed
from app.main import slots, emergency, propose

def test_clock_words():
 assert resolve_date('kal')==date(2026,12,16)
 assert resolve_date('parson')==date(2026,12,17)
 assert resolve_date('Friday')==date(2026,12,18)
 assert resolve_date('next Monday')==date(2026,12,21)

def test_emergency():
 assert emergency("severe chest pain, can't breathe")
 assert emergency('saans nahi aa rahi')

def test_seed_and_unique():
 init_db();c=connect();seed(c);assert c.execute("select count(*) from appointments where status='BOOKED'").fetchone()[0]==3
 try:
  c.execute("insert into appointments values('dup','nadia','hira@shifacare.example','2026-12-17T11:00','BOOKED','','self','')");c.commit();assert False
 except Exception:c.rollback()
 seed(c);c.close()

def test_slots():
 c=connect();seed(c);assert '2026-12-18T11:00' in slots(c,'nadia',date(2026,12,18));assert slots(c,'kashif',date(2026,12,15))==[];c.close()

def test_existing_database_is_not_reseeded_on_restart():
 c=connect();c.execute('DELETE FROM appointments');c.commit();c.close()
 init_db();c=connect();assert c.execute('SELECT COUNT(*) FROM appointments').fetchone()[0]==0
 seed(c);c.close()
