from datetime import date

from models.patient import Patient


class Newborn(Patient):
    """A baby registered at birth. Multilevel inheritance: Person -> Patient -> Newborn."""

    def __init__(self, first_name, last_name, sex, birth_date, birth_weight_kg,
                 apgar_score=None, mother_id=None, patient_id=None):
        super().__init__(first_name, last_name, sex, birth_date, patient_id=patient_id)
        self.birth_weight_kg = birth_weight_kg
        self.apgar_score = apgar_score
        self.mother_id = mother_id

    @property
    def birth_weight_kg(self):
        return self.__birth_weight_kg

    @birth_weight_kg.setter
    def birth_weight_kg(self, value):
        if not 0.3 <= value <= 7:
            raise ValueError("Birth weight must be between 0.3 and 7 kg.")
        self.__birth_weight_kg = value

    @property
    def apgar_score(self):
        return self.__apgar_score

    @apgar_score.setter
    def apgar_score(self, value):
        if value is not None and not 0 <= value <= 10:
            raise ValueError("Apgar score must be between 0 and 10.")
        self.__apgar_score = value

    @staticmethod
    def classify_apgar(score):
        if score is None:
            return "Not recorded"
        if score >= 7:
            return "Normal"
        return "Needs monitoring" if score >= 4 else "Needs urgent care"

    def age_in_days(self):
        return (date.today() - self.date_of_birth).days

    def weight_category(self):
        if self.birth_weight_kg < 2.5:
            return "Low birth weight"
        return "High birth weight" if self.birth_weight_kg > 4.0 else "Normal weight"

    def get_role(self):
        return "Newborn"

    def get_summary(self):
        return (f"{self.full_name}, {self.age_in_days()} days old, {self.birth_weight_kg} kg "
                f"({self.weight_category()}), Apgar: {Newborn.classify_apgar(self.apgar_score)}")
