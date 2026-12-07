# SaloneCare

**Every patient. Every record. Safely.**

SaloneCare is a clinic record and care-tracking system for Sierra Leone's clinics and health centres
(PROG211 Object-Oriented Programming 1 group project). Built with **Python OOP**, **PyQt6** and **PostgreSQL**.
*Salone* is what Sierra Leoneans call their country; *Care* is what the software is for.

## The problem
Paper records get lost, a returning patient is a stranger again, a doctor can prescribe a medicine the patient is
allergic to without knowing it, high-risk pregnancies are noticed late, and babies miss vaccines because nobody
tracks the schedule. SaloneCare keeps one searchable record per person and warns staff before something goes wrong.

## Features
- Patients: register, search, update and deactivate (soft delete, never lost)
- Appointments: book and cancel; double-booking is blocked by a database trigger
- Consultations and prescriptions with automatic stock control
- Reports from database views, and an audit log of changes to patient data
- **Dashboard** with live counters (patients, appointments today, pregnancies, births, overdue vaccines, low stock)

### Unique features
| Feature | What it does |
|---|---|
| **Allergy Guard** | Warns the doctor on screen when a medicine conflicts with the patient's allergy; the database refuses the prescription as a final safety net |
| **Maternity and Childbirth** | Register pregnancies (due date calculated), record antenatal visits and childbirth. Age under 18 or 35+, five or more pregnancies, high blood pressure (possible pre-eclampsia) and severe anaemia automatically flag a pregnancy HIGH RISK |
| **Mother and Baby Link** | Every live birth automatically becomes a patient linked to the mother, so the child's record starts on day one |
| **Child Immunisation Tracker** | The baby's routine vaccine schedule is created automatically and shown as Overdue, Due soon or Upcoming |

The vaccine schedule follows published descriptions of Sierra Leone's national immunisation programme (birth, 6/10/14 weeks,
9 and 15 months). Confirm it against the current national card before real use. The risk rules are simple screening flags,
not diagnoses, and SaloneCare does not replace clinical judgement. One baby per delivery is supported (no twins yet).

## Quick start (easiest)
From the folder that contains the project:
```
python3 patient_record_system
```
(or from inside the project folder: `python3 .` or `python3 run.py`)

**Windows:** install Python 3.10+ (tick "Add Python to PATH") and PostgreSQL (remember the `postgres` password), then double-click `run_windows.bat` or run `python run.py`. Type the PostgreSQL password if asked.

`run.py` installs the Python packages on first run (into a local `venv`), finds a working PostgreSQL login, creates the
database and loads or upgrades the tables, then starts SaloneCare. It needs PostgreSQL installed and running
(Postgres.app is the simplest on a Mac).

## Double-click app (macOS)
```
bash build_app.sh
```
Builds `dist/SaloneCare.app`. Drag it to Applications and double-click it: no terminal needed afterwards. It opens
Postgres.app if installed, finds a working login (asking for the password in a window if needed), creates the database
on first run and opens SaloneCare. Launcher code: `launcher.py` and `database/bootstrap.py`.

## Manual setup
1. Install Python 3.10+ and PostgreSQL 12+.
2. `pip install -r requirements.txt`
3. Create the database and load the three SQL files in order:
   ```
   createdb -U postgres patient_db
   psql -U postgres -d patient_db -f database/schema.sql
   psql -U postgres -d patient_db -f database/allergy_guard.sql
   psql -U postgres -d patient_db -f database/maternity.sql
   ```
4. Optional connection settings: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`
   (defaults: localhost, 5432, patient_db, postgres, postgres).
5. `python main.py`. Console OOP demo (no database): `python demo.py`

## Example usage
- Patients tab: add `Aminata Bangura, Female, 1990-05-20, +23277123456, allergy: Penicillin`.
- Medical Records tab: choose her and the medicine *Amoxicillin 250mg*. A red ALLERGY ALERT appears and saving is refused.
- Maternity tab: register her pregnancy with a last menstrual period date; the due date and trimester show instantly.
  Record a delivery: the baby becomes a new patient and the Immunisation tab lists the vaccines due.

Console demo (`python demo.py`):
```
Allergy Guard blocks: Amoxicillin 250mg (Penicillin) conflicts with the recorded allergy: penicillin
Newborn: Fatu Koroma (ID None)
   Fatu Koroma, 0 days old, 3.2 kg (Normal weight), Apgar: Normal
```

## OOP concepts applied
| Concept | Where |
|---|---|
| Classes and objects | `models/`: Person, Patient, Doctor, Appointment, MedicalRecord, Pregnancy, Newborn, AllergyGuard |
| Instance, class and static methods | `Patient.get_age`, `Patient.from_db_row`, `Person.validate_phone`, `Pregnancy.calculate_edd`, `AllergyGuard.conflict` |
| Data structures | dict in `PatientService`, list in `ClinicService`, tuples for constants, `REPORTS` dict |
| Encapsulation | private `__attributes` with `@property` getters/setters |
| Inheritance | single `Patient(Person)`, multiple `Doctor(Person, Auditable)`, hierarchical (Patient and Doctor), multilevel `Person -> Patient -> Newborn` |
| Polymorphism / ABC | abstract `Person.get_role()` and `get_summary()` overridden in subclasses; every tab has `refresh()` |
| Database | psycopg2, stored procedures, triggers, views (`database/*.sql`) |

## Digital Public Goods (DPG) alignment
- **Open source**: MIT licence; built only with open-source tools (Python, PyQt6, PostgreSQL).
- **Open standards and data**: standard SQL and a documented schema; data can be exported with any PostgreSQL tool.
- **Privacy and security**: parameterized queries prevent SQL injection; passwords are stored as hashes; patient records are soft-deleted; every change to patients and medical records is written to `audit_log`.
- **Do no harm**: input validation, Allergy Guard, stock protection, double-booking prevention and high-risk pregnancy flags reduce clinical and administrative errors.
- **Documentation**: this README, commented SQL and the group report.
- **Accessibility and adaptability**: simple tabbed GUI with labelled fields; layered design (models, services, GUI) that other clinics can adapt.

## Project structure
```
models/     domain classes (OOP)
services/   business logic and database access
gui/        PyQt6 windows and tabs (theme.py = the modern look)
database/   db_connection.py, bootstrap.py, schema.sql, allergy_guard.sql, maternity.sql
main.py     GUI entry point     run.py / __main__.py   terminal launcher     launcher.py   app entry point
demo.py     console demo        build_app.sh           builds SaloneCare.app
```


## Doctor sign-in and security

* First launch: click **Create account**. The first account becomes the **admin** and you choose a **hospital access code**; other doctors need that code to register.
* Registration records name, gender, date of birth, national ID, medical licence number, qualification, specialization, department, phone, email, username and password (button: *Suggest a strong password*).
* Passwords are never stored: only a salted PBKDF2-SHA256 hash (310,000 rounds) in PostgreSQL, so your account is remembered between runs. "Remember my username" is optional on the sign-in screen.
* 5 wrong passwords lock the account for 15 minutes; every sign-in, failure, lockout and password change is written to `login_log` (admin report: *Login history*).
* The round icon at the top right opens the profile menu: My profile, Change password, Sign out. The app also signs out after 15 minutes of inactivity.
* Database script: `database/auth.sql` (applied automatically).

## Database (Database Systems project)

| File | Purpose |
|---|---|
| `database/schema.sql`, `allergy_guard.sql`, `maternity.sql`, `auth.sql` | tables, constraints, sample data, procedures, triggers, views |
| `database/indexes.sql` | indexes (foreign keys, partial indexes) |
| `database/queries.sql` | SQL queries for the demonstration |
| `database/transactions_demo.sql` | BEGIN / COMMIT / ROLLBACK / SAVEPOINT examples |
| `database/docs/physical_model.png` | physical model (ERD) |
| `database/tests/run_db_tests.py`, `test_results.txt` | 30 automated database tests and their results |

Load order by hand: `schema.sql`, `allergy_guard.sql`, `maternity.sql`, `auth.sql`, `indexes.sql`.
The Python app creates everything automatically on first run. The database supports the OOP application through `database/db_connection.py` (Singleton connection) and the classes in `services/`.
