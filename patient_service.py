from models.patient import Patient


class PatientService:
    """CRUD for patients. Keeps a dict in memory and syncs it with PostgreSQL."""

    def __init__(self, db):
        self.db = db
        self._patients = {}

    def load_all(self):
        rows = self.db.query(
            "SELECT * FROM patients WHERE is_active ORDER BY last_name, first_name")
        self._patients = {r["patient_id"]: Patient.from_db_row(r) for r in rows}
        return list(self._patients.values())

    def get(self, patient_id):
        return self._patients.get(patient_id)

    def add(self, patient):
        rows = self.db.call("sp_register_patient", (
            patient.first_name, patient.last_name, patient.gender,
            patient.date_of_birth, patient.phone, patient.address,
            patient.blood_group, patient.allergies,
            patient.emergency_name, patient.emergency_phone, None))
        patient.patient_id = rows[0]["p_patient_id"]
        self._patients[patient.patient_id] = patient
        return patient.patient_id

    def update(self, patient):
        self.db.query(
            """UPDATE patients SET first_name=%s, last_name=%s, gender=%s,
               date_of_birth=%s, phone=%s, address=%s, blood_group=%s,
               allergies=%s, emergency_contact_name=%s, emergency_contact_phone=%s
               WHERE patient_id=%s""",
            (patient.first_name, patient.last_name, patient.gender,
             patient.date_of_birth, patient.phone, patient.address,
             patient.blood_group, patient.allergies, patient.emergency_name,
             patient.emergency_phone, patient.patient_id))
        self._patients[patient.patient_id] = patient

    def delete(self, patient_id):
        self.db.query("UPDATE patients SET is_active = FALSE WHERE patient_id = %s",
                      (patient_id,))
        self._patients.pop(patient_id, None)

    def search(self, text=""):
        text = text.strip().lower()
        return [p for p in self._patients.values()
                if text in p.full_name.lower() or text in p.phone]

    def display(self):
        for patient in self._patients.values():
            print(patient.get_summary())
