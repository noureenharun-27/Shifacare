def list_for_patient(connection,patient_id):
    return [dict(row) for row in connection.execute("SELECT a.*,d.name doctor_name,d.speciality FROM appointments a JOIN doctors d ON d.id=a.doctor_id WHERE a.patient_id=? AND a.status='BOOKED' ORDER BY start_at",(patient_id,))]
