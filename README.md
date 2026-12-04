# Patient Record System (PROG211 Group Project)

A Python OOP application with a **PyQt6** GUI and a **PostgreSQL** database for
managing patients, doctors, appointments, consultations and prescriptions in a
small clinic.

## Features
- Register, search, update and deactivate patients
- Book and cancel appointments (double-booking is blocked by a database trigger)
- Record consultations and prescriptions (stock is checked and deducted automatically)
- Reports from database views: patient summary, upcoming appointments, low stock, doctor workload, audit log

## Quick start (easiest)
From the folder that contains the project:
```
python3 patient_record_system
```
(or from inside the project folder: `python3 .` or `python3 run.py`)
`run.py` installs the Python packages on first run (into a local `venv`), finds a working PostgreSQL login, creates the database and tables if they are missing, and starts the app. It needs PostgreSQL to be installed and running (Postgres.app on Mac is the simplest).

## Double-click app (macOS)
```
bash build_app.sh
```
This builds `dist/Patient Record System.app`. Drag it into Applications and double-click it: no terminal
or code is needed afterwards. On start it opens Postgres.app if it is installed, finds a working PostgreSQL
login (asking for the password in a window if needed), creates the database and tables on the first run,
and opens the system. Launcher code: `launcher.py` and `database/bootstrap.py`.

## Manual setup
1. Install Python 3.10+ and PostgreSQL 12+.
2. `pip install -r requirements.txt`
3. Create the database and load the schema:
   ```
   createdb -U postgres patient_db
   psql -U postgres -d patient_db -f database/schema.sql
   ```
4. (Optional) set connection details: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`
   (defaults: localhost, 5432, patient_db, postgres, postgres).
5. Run the app: `python main.py`
6. Run the console OOP demo (no database needed): `python demo.py`

## Example usage
Input (Patients tab): `Aminata Bangura, Female, 1990-05-20, +23277123456, A+`
Output: "Patient registered." and the patient appears in the table with age 36.

Console demo output (`python demo.py`):
```
Patient: Fatmata Sesay (ID None)
   Fatmata Sesay, 28 yrs, Female, blood group O+
Doctor: Mohamed Kamara [General Practitioner]
Validation blocked: Phone must be 7-15 digits, optionally starting with +.
```

## OOP concepts applied
| Concept | Where |
|---|---|
| Classes and objects | `models/` (Person, Patient, Doctor, Appointment, MedicalRecord) |
| Instance, class and static methods | `Patient.get_age`, `Patient.from_db_row`, `Person.validate_phone` |
| Data structures | dict in `PatientService`, list in `ClinicService`, tuples for constants |
| Encapsulation | private `__attributes` with `@property` getters/setters |
| Inheritance | single (`Patient(Person)`), multiple (`Doctor(Person, Auditable)`), hierarchical |
| Polymorphism / ABC | abstract `Person.get_role()` and `get_summary()` overridden in subclasses |
| Database | psycopg2, stored procedures, triggers, views (`database/schema.sql`) |

## Digital Public Goods (DPG) alignment
- **Open source**: released under the MIT licence; built only with open-source tools (Python, PyQt6, PostgreSQL).
- **Open standards and data**: standard SQL and a documented schema; data can be exported with any PostgreSQL tool.
- **Privacy and security**: parameterized queries prevent SQL injection; passwords are stored as hashes; patient records are soft-deleted (never lost); every change to patients and records is written to `audit_log`.
- **Do no harm**: input validation, stock protection and double-booking prevention reduce clinical and administrative errors.
- **Documentation**: this README, the inline schema comments and the group report.
- **Accessibility and adaptability**: simple tabbed GUI with labelled fields; the domain-neutral layered design (models, services, GUI) can be adapted to other clinics.

## Project structure
```
models/     domain classes (OOP)
services/   business logic and database access
gui/        PyQt6 windows and tabs
database/   db_connection.py and schema.sql
main.py     GUI entry point        demo.py   console demo
run.py      terminal launcher      launcher.py  double-click app entry point
```
