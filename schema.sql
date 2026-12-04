-- =====================================================================
-- PATIENT RECORD SYSTEM - PostgreSQL Schema (PROG211 Group Project)
-- Requires PostgreSQL 11+ (uses CREATE PROCEDURE / CALL)
-- Run: psql -U postgres -d patient_db -f schema.sql
-- =====================================================================

-- DROP in dependency order (handy while developing)
DROP VIEW IF EXISTS v_doctor_workload, v_low_stock_medications, v_patient_history,
                    v_upcoming_appointments, v_patient_summary CASCADE;
DROP TABLE IF EXISTS audit_log, prescriptions, medical_records, appointments,
                     medications, doctors, patients, users, departments CASCADE;

-- =====================================================================
-- 1. TABLES
-- =====================================================================

CREATE TABLE departments (
    department_id  SERIAL PRIMARY KEY,
    name           VARCHAR(100) NOT NULL UNIQUE,
    description    TEXT
);

CREATE TABLE users (                      -- login accounts
    user_id        SERIAL PRIMARY KEY,
    username       VARCHAR(50)  NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL, -- store a hash (bcrypt), never plain text
    role           VARCHAR(20)  NOT NULL
                   CHECK (role IN ('admin','doctor','receptionist')),
    is_active      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE doctors (
    doctor_id      SERIAL PRIMARY KEY,
    user_id        INT UNIQUE REFERENCES users(user_id) ON DELETE SET NULL,
    department_id  INT REFERENCES departments(department_id) ON DELETE SET NULL,
    first_name     VARCHAR(50) NOT NULL,
    last_name      VARCHAR(50) NOT NULL,
    specialization VARCHAR(100),
    phone          VARCHAR(20),
    email          VARCHAR(100) UNIQUE,
    created_at     TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE patients (
    patient_id               SERIAL PRIMARY KEY,
    first_name               VARCHAR(50) NOT NULL,
    last_name                VARCHAR(50) NOT NULL,
    gender                   VARCHAR(10) NOT NULL CHECK (gender IN ('Male','Female','Other')),
    date_of_birth            DATE NOT NULL CHECK (date_of_birth <= CURRENT_DATE),
    phone                    VARCHAR(20),
    address                  TEXT,
    blood_group              VARCHAR(3) CHECK (blood_group IN ('A+','A-','B+','B-','AB+','AB-','O+','O-')),
    allergies                TEXT,
    emergency_contact_name   VARCHAR(100),
    emergency_contact_phone  VARCHAR(20),
    is_active                BOOLEAN NOT NULL DEFAULT TRUE,   -- soft delete
    registered_at            TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at               TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE appointments (
    appointment_id   SERIAL PRIMARY KEY,
    patient_id       INT NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    doctor_id        INT NOT NULL REFERENCES doctors(doctor_id)   ON DELETE RESTRICT,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    reason           TEXT,
    status           VARCHAR(15) NOT NULL DEFAULT 'Scheduled'
                     CHECK (status IN ('Scheduled','Completed','Cancelled','No-Show')),
    created_at       TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE medical_records (
    record_id        SERIAL PRIMARY KEY,
    patient_id       INT NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    doctor_id        INT NOT NULL REFERENCES doctors(doctor_id)   ON DELETE RESTRICT,
    appointment_id   INT REFERENCES appointments(appointment_id)  ON DELETE SET NULL,
    symptoms         TEXT,
    diagnosis        TEXT NOT NULL,
    treatment_notes  TEXT,
    visit_date       TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE medications (
    medication_id  SERIAL PRIMARY KEY,
    name           VARCHAR(100) NOT NULL UNIQUE,
    dosage_form    VARCHAR(30),                 -- tablet, syrup, injection...
    stock_quantity INT NOT NULL DEFAULT 0 CHECK (stock_quantity >= 0),
    reorder_level  INT NOT NULL DEFAULT 20,
    unit_price     NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (unit_price >= 0)
);

CREATE TABLE prescriptions (
    prescription_id SERIAL PRIMARY KEY,
    record_id       INT NOT NULL REFERENCES medical_records(record_id) ON DELETE CASCADE,
    medication_id   INT NOT NULL REFERENCES medications(medication_id) ON DELETE RESTRICT,
    dosage          VARCHAR(50) NOT NULL,       -- e.g. 500mg
    frequency       VARCHAR(50) NOT NULL,       -- e.g. 3 times daily
    duration_days   INT NOT NULL CHECK (duration_days > 0),
    quantity        INT NOT NULL CHECK (quantity > 0)
);

CREATE TABLE audit_log (
    log_id      SERIAL PRIMARY KEY,
    table_name  VARCHAR(50) NOT NULL,
    operation   VARCHAR(10) NOT NULL,           -- INSERT / UPDATE / DELETE
    record_id   INT,
    old_data    JSONB,
    new_data    JSONB,
    changed_by  TEXT NOT NULL DEFAULT CURRENT_USER,
    changed_at  TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Indexes for common lookups
CREATE INDEX idx_patients_name       ON patients (last_name, first_name);
CREATE INDEX idx_appointments_doc    ON appointments (doctor_id, appointment_date);
CREATE INDEX idx_records_patient     ON medical_records (patient_id);

-- =====================================================================
-- 2. TRIGGERS (functions first, then the triggers)
-- =====================================================================

-- 2.1 Auto-update "updated_at" on patients
CREATE OR REPLACE FUNCTION fn_set_updated_at() RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_patients_updated_at
BEFORE UPDATE ON patients
FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();

-- 2.2 Generic audit trigger (pass the primary-key column name as argument)
CREATE OR REPLACE FUNCTION fn_audit() RETURNS TRIGGER AS $$
DECLARE
    pk_col TEXT := TG_ARGV[0];
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit_log(table_name, operation, record_id, new_data)
        VALUES (TG_TABLE_NAME, TG_OP, (to_jsonb(NEW)->>pk_col)::INT, to_jsonb(NEW));
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_log(table_name, operation, record_id, old_data, new_data)
        VALUES (TG_TABLE_NAME, TG_OP, (to_jsonb(NEW)->>pk_col)::INT, to_jsonb(OLD), to_jsonb(NEW));
        RETURN NEW;
    ELSE
        INSERT INTO audit_log(table_name, operation, record_id, old_data)
        VALUES (TG_TABLE_NAME, TG_OP, (to_jsonb(OLD)->>pk_col)::INT, to_jsonb(OLD));
        RETURN OLD;
    END IF;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_audit_patients
AFTER INSERT OR UPDATE OR DELETE ON patients
FOR EACH ROW EXECUTE FUNCTION fn_audit('patient_id');

CREATE TRIGGER trg_audit_medical_records
AFTER INSERT OR UPDATE OR DELETE ON medical_records
FOR EACH ROW EXECUTE FUNCTION fn_audit('record_id');

-- 2.3 Prevent double-booking a doctor and booking in the past
CREATE OR REPLACE FUNCTION fn_check_appointment() RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' AND (NEW.appointment_date + NEW.appointment_time) < NOW() THEN
        RAISE EXCEPTION 'Cannot book an appointment in the past.';
    END IF;

    IF NEW.status = 'Scheduled' AND EXISTS (
        SELECT 1 FROM appointments a
        WHERE a.doctor_id        = NEW.doctor_id
          AND a.appointment_date = NEW.appointment_date
          AND a.appointment_time = NEW.appointment_time
          AND a.status           = 'Scheduled'
          AND a.appointment_id  <> COALESCE(NEW.appointment_id, -1)
    ) THEN
        RAISE EXCEPTION 'Doctor already has an appointment at % on %.',
                        NEW.appointment_time, NEW.appointment_date;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_check_appointment
BEFORE INSERT OR UPDATE ON appointments
FOR EACH ROW EXECUTE FUNCTION fn_check_appointment();

-- 2.4 Deduct stock when a prescription is added (blocks if not enough stock)
CREATE OR REPLACE FUNCTION fn_deduct_stock() RETURNS TRIGGER AS $$
BEGIN
    UPDATE medications
       SET stock_quantity = stock_quantity - NEW.quantity
     WHERE medication_id = NEW.medication_id
       AND stock_quantity >= NEW.quantity;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Insufficient stock for medication id %.', NEW.medication_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_deduct_stock
BEFORE INSERT ON prescriptions
FOR EACH ROW EXECUTE FUNCTION fn_deduct_stock();

-- 2.5 Mark appointment Completed when a medical record is linked to it
CREATE OR REPLACE FUNCTION fn_complete_appointment() RETURNS TRIGGER AS $$
BEGIN
    IF NEW.appointment_id IS NOT NULL THEN
        UPDATE appointments SET status = 'Completed'
         WHERE appointment_id = NEW.appointment_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_complete_appointment
AFTER INSERT ON medical_records
FOR EACH ROW EXECUTE FUNCTION fn_complete_appointment();

-- =====================================================================
-- 3. STORED PROCEDURES / FUNCTIONS
-- =====================================================================

-- 3.1 Register a patient (INOUT returns the new id)
CREATE OR REPLACE PROCEDURE sp_register_patient(
    p_first_name VARCHAR, p_last_name VARCHAR, p_gender VARCHAR, p_dob DATE,
    p_phone VARCHAR, p_address TEXT, p_blood_group VARCHAR, p_allergies TEXT,
    p_em_name VARCHAR, p_em_phone VARCHAR,
    INOUT p_patient_id INT DEFAULT NULL)
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO patients(first_name,last_name,gender,date_of_birth,phone,address,
                         blood_group,allergies,emergency_contact_name,emergency_contact_phone)
    VALUES (p_first_name,p_last_name,p_gender,p_dob,p_phone,p_address,
            p_blood_group,p_allergies,p_em_name,p_em_phone)
    RETURNING patient_id INTO p_patient_id;
END;
$$;

-- 3.2 Book an appointment (triggers validate double-booking)
CREATE OR REPLACE PROCEDURE sp_book_appointment(
    p_patient_id INT, p_doctor_id INT, p_date DATE, p_time TIME, p_reason TEXT)
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM patients WHERE patient_id = p_patient_id AND is_active) THEN
        RAISE EXCEPTION 'Patient % not found or inactive.', p_patient_id;
    END IF;
    INSERT INTO appointments(patient_id, doctor_id, appointment_date, appointment_time, reason)
    VALUES (p_patient_id, p_doctor_id, p_date, p_time, p_reason);
END;
$$;

-- 3.3 Cancel an appointment
CREATE OR REPLACE PROCEDURE sp_cancel_appointment(p_appointment_id INT)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE appointments SET status = 'Cancelled'
     WHERE appointment_id = p_appointment_id AND status = 'Scheduled';
    IF NOT FOUND THEN
        RAISE EXCEPTION 'No scheduled appointment with id %.', p_appointment_id;
    END IF;
END;
$$;

-- 3.4 Add a prescription (stock handled by trigger)
CREATE OR REPLACE PROCEDURE sp_add_prescription(
    p_record_id INT, p_medication_id INT, p_dosage VARCHAR,
    p_frequency VARCHAR, p_duration INT, p_quantity INT)
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO prescriptions(record_id, medication_id, dosage, frequency, duration_days, quantity)
    VALUES (p_record_id, p_medication_id, p_dosage, p_frequency, p_duration, p_quantity);
END;
$$;

-- 3.5 Function: full history for one patient
CREATE OR REPLACE FUNCTION fn_get_patient_history(p_patient_id INT)
RETURNS TABLE (visit_date TIMESTAMP, doctor TEXT, diagnosis TEXT,
               treatment_notes TEXT, medication VARCHAR, dosage VARCHAR)
LANGUAGE sql AS $$
    SELECT mr.visit_date,
           'Dr. ' || d.first_name || ' ' || d.last_name,
           mr.diagnosis, mr.treatment_notes, m.name, pr.dosage
      FROM medical_records mr
      JOIN doctors d           ON d.doctor_id = mr.doctor_id
      LEFT JOIN prescriptions pr ON pr.record_id = mr.record_id
      LEFT JOIN medications m    ON m.medication_id = pr.medication_id
     WHERE mr.patient_id = p_patient_id
     ORDER BY mr.visit_date DESC;
$$;

-- =====================================================================
-- 4. VIEWS
-- =====================================================================

CREATE VIEW v_patient_summary AS
SELECT p.patient_id,
       p.first_name || ' ' || p.last_name           AS full_name,
       p.gender,
       DATE_PART('year', AGE(p.date_of_birth))::INT AS age,
       p.phone, p.blood_group, p.allergies,
       COUNT(mr.record_id)                          AS total_visits,
       MAX(mr.visit_date)                           AS last_visit
FROM patients p
LEFT JOIN medical_records mr ON mr.patient_id = p.patient_id
WHERE p.is_active
GROUP BY p.patient_id;

CREATE VIEW v_upcoming_appointments AS
SELECT a.appointment_id, a.appointment_date, a.appointment_time,
       p.first_name || ' ' || p.last_name  AS patient,
       'Dr. ' || d.last_name               AS doctor,
       dep.name                            AS department,
       a.reason
FROM appointments a
JOIN patients p ON p.patient_id = a.patient_id
JOIN doctors  d ON d.doctor_id  = a.doctor_id
LEFT JOIN departments dep ON dep.department_id = d.department_id
WHERE a.status = 'Scheduled' AND a.appointment_date >= CURRENT_DATE
ORDER BY a.appointment_date, a.appointment_time;

CREATE VIEW v_patient_history AS
SELECT mr.record_id, p.patient_id,
       p.first_name || ' ' || p.last_name AS patient,
       'Dr. ' || d.last_name              AS doctor,
       mr.visit_date, mr.symptoms, mr.diagnosis, mr.treatment_notes,
       STRING_AGG(m.name || ' (' || pr.dosage || ', ' || pr.frequency || ')', '; ') AS prescriptions
FROM medical_records mr
JOIN patients p ON p.patient_id = mr.patient_id
JOIN doctors  d ON d.doctor_id  = mr.doctor_id
LEFT JOIN prescriptions pr ON pr.record_id = mr.record_id
LEFT JOIN medications   m  ON m.medication_id = pr.medication_id
GROUP BY mr.record_id, p.patient_id, p.first_name, p.last_name, d.last_name;

CREATE VIEW v_low_stock_medications AS
SELECT medication_id, name, stock_quantity, reorder_level
FROM medications
WHERE stock_quantity <= reorder_level
ORDER BY stock_quantity;

CREATE VIEW v_doctor_workload AS
SELECT d.doctor_id,
       'Dr. ' || d.first_name || ' ' || d.last_name AS doctor,
       d.specialization,
       COUNT(a.appointment_id) FILTER (WHERE a.status = 'Scheduled') AS scheduled,
       COUNT(a.appointment_id) FILTER (WHERE a.status = 'Completed') AS completed,
       COUNT(a.appointment_id) FILTER (WHERE a.status = 'Cancelled') AS cancelled
FROM doctors d
LEFT JOIN appointments a ON a.doctor_id = d.doctor_id
GROUP BY d.doctor_id;

-- =====================================================================
-- 5. SAMPLE DATA (for testing and screenshots)
-- =====================================================================

INSERT INTO departments(name, description) VALUES
 ('General Medicine','Primary care'),('Paediatrics','Children health'),('Maternity','Antenatal and delivery');

INSERT INTO users(username, password_hash, role) VALUES
 ('admin','CHANGE_ME_HASH','admin'),('dr.kamara','CHANGE_ME_HASH','doctor');

INSERT INTO doctors(user_id, department_id, first_name, last_name, specialization, phone, email) VALUES
 (2, 1, 'Mohamed','Kamara','General Practitioner','+23277000001','kamara@clinic.sl');

INSERT INTO medications(name, dosage_form, stock_quantity, reorder_level, unit_price) VALUES
 ('Paracetamol 500mg','Tablet',500,50,0.10),
 ('Amoxicillin 250mg','Capsule',200,40,0.30),
 ('Artemether-Lumefantrine','Tablet',15,30,1.50);

CALL sp_register_patient('Fatmata','Sesay','Female','1998-04-12','+23276000002',
                         'Freetown','O+','Penicillin','Ibrahim Sesay','+23276000003');

CALL sp_book_appointment(1, 1, CURRENT_DATE + 1, '10:00', 'Fever and headache');

-- Test: SELECT * FROM v_upcoming_appointments;
--       SELECT * FROM v_low_stock_medications;
--       SELECT * FROM audit_log;
