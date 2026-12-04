"""Console demo of the OOP concepts. Runs without a database."""
from datetime import date

from models.doctor import Doctor
from models.patient import Patient
from models.person import Person

patient = Patient("Fatmata", "Sesay", "Female", date(1998, 4, 12), "+23276000002",
                  blood_group="O+")
doctor = Doctor("Mohamed", "Kamara", "General Practitioner")

for person in (patient, doctor):
    print(person)
    print("  ", person.get_summary())

doctor.mark_modified("admin")
print(doctor.audit_info())

try:
    patient.phone = "abc"
except ValueError as error:
    print("Validation blocked:", error)

try:
    Person("A", "B")
except TypeError as error:
    print("Cannot instantiate abstract class:", error)

registry = {1: patient}
registry[2] = Patient("Ibrahim", "Conteh", "Male", date(1985, 1, 30))
print("Patients in memory:", len(registry), "| Persons created:", Person.total_created())
print("Valid phone?", Person.validate_phone("+23276123456"))
