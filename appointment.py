from datetime import datetime


class Appointment:
    """A booking between one patient and one doctor."""

    STATUSES = ("Scheduled", "Completed", "Cancelled", "No-Show")

    def __init__(self, patient_id, doctor_id, appointment_date, appointment_time,
                 reason="", status="Scheduled", appointment_id=None):
        self.appointment_id = appointment_id
        self.patient_id = patient_id
        self.doctor_id = doctor_id
        self.appointment_date = appointment_date
        self.appointment_time = appointment_time
        self.reason = reason
        self.status = status

    def is_upcoming(self):
        when = datetime.combine(self.appointment_date, self.appointment_time)
        return self.status == "Scheduled" and when >= datetime.now()

    @classmethod
    def from_db_row(cls, row):
        return cls(row["patient_id"], row["doctor_id"], row["appointment_date"],
                   row["appointment_time"], row["reason"] or "", row["status"],
                   row["appointment_id"])

    def get_summary(self):
        return f"{self.appointment_date} {self.appointment_time:%H:%M} [{self.status}] {self.reason}"
