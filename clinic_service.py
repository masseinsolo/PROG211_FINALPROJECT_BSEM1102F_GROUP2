from models.doctor import Doctor


class ClinicService:
    """Doctors, appointments, medical records and reports."""

    REPORTS = {
        "Patient summary": "SELECT * FROM v_patient_summary",
        "Upcoming appointments": "SELECT * FROM v_upcoming_appointments",
        "Low stock medications": "SELECT * FROM v_low_stock_medications",
        "Doctor workload": "SELECT * FROM v_doctor_workload",
        "Login history (admin)": "SELECT username, event, detail, logged_at FROM login_log ORDER BY log_id DESC LIMIT 200",
        "Active pregnancies": "SELECT * FROM v_active_pregnancies",
        "High-risk pregnancies": "SELECT * FROM v_high_risk_pregnancies",
        "Birth register": "SELECT * FROM v_birth_register",
        "Vaccines due": "SELECT * FROM v_vaccines_due",
        "Do-not-prescribe list (Allergy Guard)": "SELECT * FROM v_do_not_prescribe",
        "Audit log (latest 50)": """SELECT log_id, table_name, operation, record_id,
            changed_by, changed_at FROM audit_log ORDER BY log_id DESC LIMIT 50""",
    }

    def __init__(self, db):
        self.db = db
        self._doctors = []

    def load_doctors(self):
        rows = self.db.query("SELECT * FROM doctors ORDER BY last_name")
        self._doctors = [Doctor.from_db_row(r) for r in rows]
        return self._doctors

    def list_medications(self):
        return self.db.query("SELECT medication_id, name, drug_class FROM medications ORDER BY name")

    def book_appointment(self, appt):
        self.db.call("sp_book_appointment", (
            appt.patient_id, appt.doctor_id, appt.appointment_date,
            appt.appointment_time, appt.reason))

    def cancel_appointment(self, appointment_id):
        self.db.call("sp_cancel_appointment", (appointment_id,))

    def list_appointments(self):
        return self.db.query(
            """SELECT a.appointment_id, p.first_name || ' ' || p.last_name AS patient,
                      'Dr. ' || d.last_name AS doctor, a.appointment_date,
                      a.appointment_time, a.reason, a.status
               FROM appointments a
               JOIN patients p ON p.patient_id = a.patient_id
               JOIN doctors d ON d.doctor_id = a.doctor_id
               ORDER BY a.appointment_date DESC, a.appointment_time""")

    def add_record(self, record, prescription=None):
        with self.db.transaction() as cur:
            cur.execute(
                """INSERT INTO medical_records(patient_id, doctor_id, appointment_id,
                   symptoms, diagnosis, treatment_notes)
                   VALUES (%s,%s,%s,%s,%s,%s) RETURNING record_id""",
                (record.patient_id, record.doctor_id, record.appointment_id,
                 record.symptoms, record.diagnosis, record.treatment_notes))
            record.record_id = cur.fetchone()["record_id"]
            if prescription:
                cur.execute("CALL sp_add_prescription(%s,%s,%s,%s,%s,%s)",
                            (record.record_id, *prescription))
        return record.record_id

    def patient_history(self, patient_id):
        return self.db.query(
            """SELECT record_id, visit_date, doctor, diagnosis, treatment_notes,
                      prescriptions FROM v_patient_history
               WHERE patient_id = %s ORDER BY visit_date DESC""", (patient_id,))

    def dashboard(self):
        return self.db.query("SELECT * FROM v_dashboard")[0]

    def report(self, name):
        return self.db.query(self.REPORTS[name])
