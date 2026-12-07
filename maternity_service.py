class MaternityService:
    """Pregnancy, antenatal care, childbirth and the child immunisation schedule."""

    def __init__(self, db):
        self.db = db

    def eligible_mothers(self):
        return self.db.query(
            """SELECT patient_id, first_name || ' ' || last_name AS name
               FROM patients
               WHERE is_active AND gender = 'Female'
                 AND date_of_birth <= CURRENT_DATE - INTERVAL '10 years'
               ORDER BY last_name, first_name""")

    def pregnancy_options(self):
        return self.db.query(
            """SELECT pr.pregnancy_id, p.first_name || ' ' || p.last_name AS mother,
                      p.last_name
               FROM pregnancies pr JOIN patients p ON p.patient_id = pr.patient_id
               WHERE pr.status = 'Active' ORDER BY p.last_name""")

    def register_pregnancy(self, pregnancy):
        rows = self.db.call("sp_register_pregnancy", (
            pregnancy.patient_id, pregnancy.lmp_date, pregnancy.gravida, None))
        pregnancy.pregnancy_id = rows[0]["p_pregnancy_id"]
        return pregnancy.pregnancy_id

    def active_pregnancies(self):
        return self.db.query("SELECT * FROM v_active_pregnancies")

    def record_antenatal_visit(self, pregnancy_id, visit_date, weight_kg,
                               systolic, diastolic, haemoglobin, notes):
        self.db.call("sp_record_antenatal_visit", (
            pregnancy_id, visit_date, weight_kg, systolic, diastolic,
            haemoglobin, notes))

    def record_delivery(self, pregnancy_id, doctor_id, delivered_at, delivery_type,
                        complications, baby, outcome):
        rows = self.db.call("sp_record_delivery", (
            pregnancy_id, doctor_id, delivered_at, delivery_type, complications,
            baby.first_name, baby.gender, baby.birth_weight_kg, baby.apgar_score,
            outcome, None))
        baby.patient_id = rows[0]["p_baby_patient_id"]
        return baby.patient_id

    def vaccines_due(self):
        return self.db.query("SELECT * FROM v_vaccines_due")

    def mark_vaccine_given(self, immunisation_id):
        self.db.call("sp_mark_vaccine_given", (immunisation_id,))
