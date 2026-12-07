class AllergyGuard:
    """SaloneCare's safety feature: checks a medicine against a patient's allergies."""

    _checks_made = 0

    @staticmethod
    def normalise(text):
        return (text or "").strip().lower()

    @classmethod
    def conflict(cls, allergies, medication_name, drug_class=None):
        cls._checks_made += 1
        allergies = cls.normalise(allergies)
        for key in (cls.normalise(medication_name).split(" ")[0], cls.normalise(drug_class)):
            if key and key in allergies:
                return (f"{medication_name} ({drug_class or key}) conflicts with "
                        f"the recorded allergy: {allergies}")
        return None

    @classmethod
    def checks_made(cls):
        return cls._checks_made
