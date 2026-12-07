class MedicalRecord:
    """One consultation: what the doctor found and decided."""

    def __init__(self, patient_id, doctor_id, diagnosis, symptoms="",
                 treatment_notes="", appointment_id=None, record_id=None):
        self.record_id = record_id
        self.patient_id = patient_id
        self.doctor_id = doctor_id
        self.appointment_id = appointment_id
        self.symptoms = symptoms
        self.treatment_notes = treatment_notes
        self.diagnosis = diagnosis

    @property
    def diagnosis(self):
        return self.__diagnosis

    @diagnosis.setter
    def diagnosis(self, value):
        if not value or not value.strip():
            raise ValueError("A diagnosis is required.")
        self.__diagnosis = value.strip()

    def get_summary(self):
        return f"Diagnosis: {self.diagnosis}"
