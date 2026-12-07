from datetime import datetime

from models.person import Person


class Auditable:
    """Mixin: remembers who changed an object last."""

    def mark_modified(self, user):
        self.last_modified_by = user
        self.last_modified_at = datetime.now()

    def audit_info(self):
        user = getattr(self, "last_modified_by", "nobody")
        return f"Last modified by {user}"


class Doctor(Person, Auditable):
    """A medical doctor. Multiple inheritance: Person + Auditable."""

    def __init__(self, first_name, last_name, specialization="", phone="",
                 email="", department_id=None, doctor_id=None):
        super().__init__(first_name, last_name, phone)
        self.specialization = specialization
        self.email = email
        self.department_id = department_id
        self.doctor_id = doctor_id

    @classmethod
    def from_db_row(cls, row):
        return cls(row["first_name"], row["last_name"], row["specialization"] or "",
                   row["phone"] or "", row["email"] or "",
                   row["department_id"], row["doctor_id"])

    def get_role(self):
        return "Doctor"

    def get_summary(self):
        return f"Dr. {self.full_name} - {self.specialization or 'General'}"

    def __str__(self):
        return f"{super().__str__()} [{self.specialization or 'General'}]"
