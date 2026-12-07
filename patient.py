from datetime import date

from models.person import Person


class Patient(Person):
    """A person receiving care. Single inheritance from Person."""

    BLOOD_GROUPS = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
    GENDERS = ("Male", "Female", "Other")

    def __init__(self, first_name, last_name, gender, date_of_birth, phone="",
                 address="", blood_group=None, allergies="",
                 emergency_name="", emergency_phone="", patient_id=None):
        super().__init__(first_name, last_name, phone)
        self.patient_id = patient_id
        self.gender = gender
        self.date_of_birth = date_of_birth
        self.blood_group = blood_group
        self.address = address
        self.allergies = allergies
        self.emergency_name = emergency_name
        self.emergency_phone = emergency_phone

    @property
    def gender(self):
        return self.__gender

    @gender.setter
    def gender(self, value):
        if value not in Patient.GENDERS:
            raise ValueError(f"Gender must be one of {Patient.GENDERS}.")
        self.__gender = value

    @property
    def date_of_birth(self):
        return self.__date_of_birth

    @date_of_birth.setter
    def date_of_birth(self, value):
        if value > date.today():
            raise ValueError("Date of birth cannot be in the future.")
        self.__date_of_birth = value

    @property
    def blood_group(self):
        return self.__blood_group

    @blood_group.setter
    def blood_group(self, value):
        if value in ("", None):
            self.__blood_group = None
        elif value in Patient.BLOOD_GROUPS:
            self.__blood_group = value
        else:
            raise ValueError(f"Blood group must be one of {Patient.BLOOD_GROUPS}.")

    def get_age(self):
        today = date.today()
        dob = self.date_of_birth
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    @classmethod
    def from_db_row(cls, row):
        return cls(row["first_name"], row["last_name"], row["gender"],
                   row["date_of_birth"], row["phone"] or "", row["address"] or "",
                   row["blood_group"], row["allergies"] or "",
                   row["emergency_contact_name"] or "",
                   row["emergency_contact_phone"] or "", row["patient_id"])

    def get_role(self):
        return "Patient"

    def get_summary(self):
        return f"{self.full_name}, {self.get_age()} yrs, {self.gender}, blood group {self.blood_group or 'unknown'}"

    def __str__(self):
        return f"{super().__str__()} (ID {self.patient_id})"
