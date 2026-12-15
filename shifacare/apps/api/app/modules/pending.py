def confirmation_card(connection,pending):
    old_start=None
    if pending['appointment_id']:
        row=connection.execute('SELECT start_at FROM appointments WHERE id=?',(pending['appointment_id'],)).fetchone()
        old_start=row['start_at'] if row else None
    doctor=connection.execute('SELECT name FROM doctors WHERE id=?',(pending['doctor_id'],)).fetchone()
    return {'id':pending['id'],'kind':pending['kind'],'doctor':doctor['name'],'old_start':old_start,'new_start':pending['new_start_at'],'expires_at':pending['expires_at']}
