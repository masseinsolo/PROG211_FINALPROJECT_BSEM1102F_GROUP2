-- =====================================================================
-- MATERNITY & CHILD HEALTH - SaloneCare
-- Pregnancy, antenatal care, childbirth, newborn registration and the
-- child immunisation schedule. Safe to run more than once.
-- Requires schema.sql to be loaded first.
-- =====================================================================

-- 1. Link a baby's patient record to the mother's record
ALTER TABLE patients ADD COLUMN IF NOT EXISTS mother_id INT
    REFERENCES patients(patient_id) ON DELETE SET NULL;

-- 2. Tables
CREATE TABLE IF NOT EXISTS pregnancies (
    pregnancy_id           SERIAL PRIMARY KEY,
    patient_id             INT  NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    lmp_date               DATE NOT NULL CHECK (lmp_date <= CURRENT_DATE),
    expected_delivery_date DATE,
    gravida                INT  NOT NULL DEFAULT 1 CHECK (gravida >= 1),
    risk_level             VARCHAR(10) NOT NULL DEFAULT 'Normal' CHECK (risk_level IN ('Normal','High')),
    risk_reason            TEXT,
    status                 VARCHAR(12) NOT NULL DEFAULT 'Active' CHECK (status IN ('Active','Delivered','Lost')),
    registered_at          TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS antenatal_visits (
    visit_id        SERIAL PRIMARY KEY,
    pregnancy_id    INT  NOT NULL REFERENCES pregnancies(pregnancy_id) ON DELETE CASCADE,
    visit_date      DATE NOT NULL DEFAULT CURRENT_DATE,
    gestation_weeks INT,
    weight_kg       NUMERIC(5,1) CHECK (weight_kg > 0),
    bp_systolic     INT CHECK (bp_systolic BETWEEN 50 AND 260),
    bp_diastolic    INT CHECK (bp_diastolic BETWEEN 30 AND 160),
    haemoglobin     NUMERIC(4,1) CHECK (haemoglobin > 0),
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id   SERIAL PRIMARY KEY,
    pregnancy_id  INT NOT NULL UNIQUE REFERENCES pregnancies(pregnancy_id) ON DELETE CASCADE,
    doctor_id     INT REFERENCES doctors(doctor_id) ON DELETE SET NULL,
    delivery_date TIMESTAMP NOT NULL DEFAULT NOW(),
    delivery_type VARCHAR(20) NOT NULL CHECK (delivery_type IN ('Normal','Caesarean','Assisted')),
    complications TEXT
);

CREATE TABLE IF NOT EXISTS newborns (
    newborn_id      SERIAL PRIMARY KEY,
    delivery_id     INT NOT NULL REFERENCES deliveries(delivery_id) ON DELETE CASCADE,
    patient_id      INT UNIQUE REFERENCES patients(patient_id) ON DELETE SET NULL,
    baby_name       VARCHAR(50),
    sex             VARCHAR(10) NOT NULL CHECK (sex IN ('Male','Female')),
    birth_weight_kg NUMERIC(3,2) NOT NULL CHECK (birth_weight_kg > 0 AND birth_weight_kg <= 7),
    apgar_score     INT CHECK (apgar_score BETWEEN 0 AND 10),
    outcome         VARCHAR(12) NOT NULL DEFAULT 'Live birth' CHECK (outcome IN ('Live birth','Stillbirth'))
);

CREATE TABLE IF NOT EXISTS vaccines (
    vaccine_id       SERIAL PRIMARY KEY,
    name             VARCHAR(60) NOT NULL UNIQUE,
    due_after_days   INT NOT NULL CHECK (due_after_days >= 0),
    protects_against TEXT
);

CREATE TABLE IF NOT EXISTS immunisations (
    immunisation_id SERIAL PRIMARY KEY,
    patient_id      INT NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    vaccine_id      INT NOT NULL REFERENCES vaccines(vaccine_id) ON DELETE RESTRICT,
    due_date        DATE NOT NULL,
    given_date      DATE,
    UNIQUE (patient_id, vaccine_id)
);

-- Routine childhood schedule (based on published descriptions of Sierra Leone's EPI:
-- birth, 6/10/14 weeks, 9 months, 15 months). Confirm against the current national card.
INSERT INTO vaccines(name, due_after_days, protects_against) VALUES
 ('BCG',              0,   'Tuberculosis'),
 ('OPV 0',            0,   'Polio'),
 ('Penta 1',          42,  'Diphtheria, tetanus, pertussis, hepatitis B, Hib'),
 ('OPV 1',            42,  'Polio'),
 ('PCV 1',            42,  'Pneumococcal disease'),
 ('Rotavirus 1',      42,  'Rotavirus diarrhoea'),
 ('Penta 2',          70,  'Diphtheria, tetanus, pertussis, hepatitis B, Hib'),
 ('OPV 2',            70,  'Polio'),
 ('PCV 2',            70,  'Pneumococcal disease'),
 ('Rotavirus 2',      70,  'Rotavirus diarrhoea'),
 ('Penta 3',          98,  'Diphtheria, tetanus, pertussis, hepatitis B, Hib'),
 ('OPV 3',            98,  'Polio'),
 ('PCV 3',            98,  'Pneumococcal disease'),
 ('IPV',              98,  'Polio'),
 ('Measles 1 (MCV1)', 274, 'Measles'),
 ('Yellow fever',     274, 'Yellow fever'),
 ('Measles 2 (MCV2)', 457, 'Measles')
ON CONFLICT (name) DO NOTHING;

-- 3. Helper: mark a pregnancy as high risk and record why (never repeats a reason)
CREATE OR REPLACE FUNCTION fn_add_risk(p_pregnancy_id INT, p_reason TEXT)
RETURNS VOID LANGUAGE sql AS $$
    UPDATE pregnancies
       SET risk_level  = 'High',
           risk_reason = CASE WHEN risk_reason IS NULL THEN p_reason
                              WHEN POSITION(p_reason IN risk_reason) > 0 THEN risk_reason
                              ELSE risk_reason || '; ' || p_reason END
     WHERE pregnancy_id = p_pregnancy_id;
$$;

-- 4. Trigger: validate a new pregnancy, calculate the due date and the starting risk
CREATE OR REPLACE FUNCTION fn_pregnancy_checks() RETURNS TRIGGER AS $$
DECLARE
    v_gender TEXT;
    v_dob    DATE;
    v_age    INT;
BEGIN
    SELECT gender, date_of_birth INTO v_gender, v_dob
      FROM patients WHERE patient_id = NEW.patient_id;
    IF v_gender IS DISTINCT FROM 'Female' THEN
        RAISE EXCEPTION 'Only a female patient can have a pregnancy record.';
    END IF;

    NEW.expected_delivery_date := NEW.lmp_date + 280;

    IF TG_OP = 'INSERT' THEN
        IF EXISTS (SELECT 1 FROM pregnancies
                    WHERE patient_id = NEW.patient_id AND status = 'Active') THEN
            RAISE EXCEPTION 'This patient already has an active pregnancy.';
        END IF;
        v_age := DATE_PART('year', AGE(NEW.lmp_date, v_dob));
        IF v_age < 18 THEN
            NEW.risk_level := 'High';
            NEW.risk_reason := 'Age under 18';
        ELSIF v_age >= 35 THEN
            NEW.risk_level := 'High';
            NEW.risk_reason := 'Age 35 or over';
        END IF;
        IF NEW.gravida >= 5 THEN
            NEW.risk_level := 'High';
            NEW.risk_reason := CASE WHEN NEW.risk_reason IS NULL THEN '5 or more pregnancies'
                                    ELSE NEW.risk_reason || '; 5 or more pregnancies' END;
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_pregnancy_checks ON pregnancies;
CREATE TRIGGER trg_pregnancy_checks
BEFORE INSERT OR UPDATE OF lmp_date ON pregnancies
FOR EACH ROW EXECUTE FUNCTION fn_pregnancy_checks();

-- 5. Triggers on antenatal visits: work out gestation, then watch the vital signs
CREATE OR REPLACE FUNCTION fn_antenatal_before() RETURNS TRIGGER AS $$
DECLARE
    v_lmp    DATE;
    v_status TEXT;
BEGIN
    SELECT lmp_date, status INTO v_lmp, v_status
      FROM pregnancies WHERE pregnancy_id = NEW.pregnancy_id;
    IF v_status <> 'Active' THEN
        RAISE EXCEPTION 'This pregnancy is no longer active.';
    END IF;
    IF NEW.visit_date < v_lmp THEN
        RAISE EXCEPTION 'Visit date cannot be before the last menstrual period.';
    END IF;
    NEW.gestation_weeks := (NEW.visit_date - v_lmp) / 7;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_antenatal_before ON antenatal_visits;
CREATE TRIGGER trg_antenatal_before
BEFORE INSERT ON antenatal_visits
FOR EACH ROW EXECUTE FUNCTION fn_antenatal_before();

CREATE OR REPLACE FUNCTION fn_antenatal_after() RETURNS TRIGGER AS $$
BEGIN
    IF NEW.bp_systolic >= 140 OR NEW.bp_diastolic >= 90 THEN
        PERFORM fn_add_risk(NEW.pregnancy_id, 'High blood pressure (possible pre-eclampsia)');
    END IF;
    IF NEW.haemoglobin IS NOT NULL AND NEW.haemoglobin < 7 THEN
        PERFORM fn_add_risk(NEW.pregnancy_id, 'Severe anaemia');
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_antenatal_after ON antenatal_visits;
CREATE TRIGGER trg_antenatal_after
AFTER INSERT ON antenatal_visits
FOR EACH ROW EXECUTE FUNCTION fn_antenatal_after();

-- 6. Trigger: a recorded delivery closes the pregnancy
CREATE OR REPLACE FUNCTION fn_delivery_done() RETURNS TRIGGER AS $$
BEGIN
    UPDATE pregnancies SET status = 'Delivered' WHERE pregnancy_id = NEW.pregnancy_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_delivery_done ON deliveries;
CREATE TRIGGER trg_delivery_done
AFTER INSERT ON deliveries
FOR EACH ROW EXECUTE FUNCTION fn_delivery_done();

-- 7. MOTHER AND BABY LINK: every live birth automatically becomes a patient
CREATE OR REPLACE FUNCTION fn_register_newborn() RETURNS TRIGGER AS $$
DECLARE
    v_mother patients%ROWTYPE;
    v_date   DATE;
    v_baby   INT;
BEGIN
    IF NEW.outcome <> 'Live birth' THEN
        RETURN NEW;
    END IF;
    SELECT p.* INTO v_mother
      FROM patients p
      JOIN pregnancies pr ON pr.patient_id = p.patient_id
      JOIN deliveries d   ON d.pregnancy_id = pr.pregnancy_id
     WHERE d.delivery_id = NEW.delivery_id;
    SELECT delivery_date::DATE INTO v_date FROM deliveries WHERE delivery_id = NEW.delivery_id;

    INSERT INTO patients(first_name, last_name, gender, date_of_birth, phone, address,
                         emergency_contact_name, emergency_contact_phone, mother_id)
    VALUES (COALESCE(NULLIF(TRIM(NEW.baby_name), ''), 'Baby'), v_mother.last_name, NEW.sex,
            v_date, v_mother.phone, v_mother.address,
            v_mother.first_name || ' ' || v_mother.last_name, v_mother.phone, v_mother.patient_id)
    RETURNING patient_id INTO v_baby;

    UPDATE newborns SET patient_id = v_baby WHERE newborn_id = NEW.newborn_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_register_newborn ON newborns;
CREATE TRIGGER trg_register_newborn
AFTER INSERT ON newborns
FOR EACH ROW EXECUTE FUNCTION fn_register_newborn();

-- 8. Immunisation schedule: created automatically for every baby registered at birth
CREATE OR REPLACE FUNCTION fn_schedule_immunisations(p_patient_id INT) RETURNS INT
LANGUAGE plpgsql AS $$
DECLARE
    v_count INT;
BEGIN
    INSERT INTO immunisations(patient_id, vaccine_id, due_date)
    SELECT p.patient_id, v.vaccine_id, p.date_of_birth + v.due_after_days
      FROM patients p CROSS JOIN vaccines v
     WHERE p.patient_id = p_patient_id
    ON CONFLICT (patient_id, vaccine_id) DO NOTHING;
    GET DIAGNOSTICS v_count = ROW_COUNT;
    RETURN v_count;
END;
$$;

CREATE OR REPLACE FUNCTION fn_schedule_on_birth() RETURNS TRIGGER AS $$
BEGIN
    IF NEW.mother_id IS NOT NULL THEN
        PERFORM fn_schedule_immunisations(NEW.patient_id);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_schedule_on_birth ON patients;
CREATE TRIGGER trg_schedule_on_birth
AFTER INSERT ON patients
FOR EACH ROW EXECUTE FUNCTION fn_schedule_on_birth();

-- 9. Stored procedures
CREATE OR REPLACE PROCEDURE sp_register_pregnancy(
    p_patient_id INT, p_lmp DATE, p_gravida INT,
    INOUT p_pregnancy_id INT DEFAULT NULL)
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO pregnancies(patient_id, lmp_date, gravida)
    VALUES (p_patient_id, p_lmp, p_gravida)
    RETURNING pregnancy_id INTO p_pregnancy_id;
END;
$$;

CREATE OR REPLACE PROCEDURE sp_record_antenatal_visit(
    p_pregnancy_id INT, p_visit_date DATE, p_weight NUMERIC,
    p_systolic INT, p_diastolic INT, p_haemoglobin NUMERIC, p_notes TEXT)
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO antenatal_visits(pregnancy_id, visit_date, weight_kg, bp_systolic,
                                 bp_diastolic, haemoglobin, notes)
    VALUES (p_pregnancy_id, p_visit_date, p_weight, p_systolic, p_diastolic,
            p_haemoglobin, p_notes);
END;
$$;

CREATE OR REPLACE PROCEDURE sp_record_delivery(
    p_pregnancy_id INT, p_doctor_id INT, p_delivery_date TIMESTAMP,
    p_type VARCHAR, p_complications TEXT, p_baby_name VARCHAR, p_sex VARCHAR,
    p_weight NUMERIC, p_apgar INT, p_outcome VARCHAR,
    INOUT p_baby_patient_id INT DEFAULT NULL)
LANGUAGE plpgsql AS $$
DECLARE
    v_lmp         DATE;
    v_delivery_id INT;
BEGIN
    SELECT lmp_date INTO v_lmp FROM pregnancies
     WHERE pregnancy_id = p_pregnancy_id AND status = 'Active';
    IF v_lmp IS NULL THEN
        RAISE EXCEPTION 'Pregnancy % is not active (already delivered or not found).', p_pregnancy_id;
    END IF;
    IF p_delivery_date::DATE > CURRENT_DATE THEN
        RAISE EXCEPTION 'Delivery date cannot be in the future.';
    END IF;
    IF p_delivery_date::DATE <= v_lmp THEN
        RAISE EXCEPTION 'Delivery date must be after the last menstrual period.';
    END IF;

    INSERT INTO deliveries(pregnancy_id, doctor_id, delivery_date, delivery_type, complications)
    VALUES (p_pregnancy_id, p_doctor_id, p_delivery_date, p_type, p_complications)
    RETURNING delivery_id INTO v_delivery_id;

    INSERT INTO newborns(delivery_id, baby_name, sex, birth_weight_kg, apgar_score, outcome)
    VALUES (v_delivery_id, p_baby_name, p_sex, p_weight, p_apgar, p_outcome);

    SELECT patient_id INTO p_baby_patient_id FROM newborns WHERE delivery_id = v_delivery_id;
END;
$$;

CREATE OR REPLACE PROCEDURE sp_mark_vaccine_given(
    p_immunisation_id INT, p_date DATE DEFAULT CURRENT_DATE)
LANGUAGE plpgsql AS $$
BEGIN
    IF p_date > CURRENT_DATE THEN
        RAISE EXCEPTION 'A vaccine cannot be given in the future.';
    END IF;
    UPDATE immunisations SET given_date = p_date
     WHERE immunisation_id = p_immunisation_id AND given_date IS NULL;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Immunisation % not found or already given.', p_immunisation_id;
    END IF;
END;
$$;

-- 10. Views
CREATE OR REPLACE VIEW v_active_pregnancies AS
SELECT pr.pregnancy_id,
       p.first_name || ' ' || p.last_name           AS mother,
       DATE_PART('year', AGE(p.date_of_birth))::INT AS age,
       pr.lmp_date,
       pr.expected_delivery_date,
       (CURRENT_DATE - pr.lmp_date) / 7             AS weeks_pregnant,
       CASE WHEN (CURRENT_DATE - pr.lmp_date) / 7 < 13 THEN '1st'
            WHEN (CURRENT_DATE - pr.lmp_date) / 7 < 28 THEN '2nd'
            ELSE '3rd' END                          AS trimester,
       pr.expected_delivery_date - CURRENT_DATE     AS days_to_due,
       pr.risk_level,
       pr.risk_reason,
       COUNT(av.visit_id)                           AS antenatal_visits,
       MAX(av.visit_date)                           AS last_visit
FROM pregnancies pr
JOIN patients p ON p.patient_id = pr.patient_id
LEFT JOIN antenatal_visits av ON av.pregnancy_id = pr.pregnancy_id
WHERE pr.status = 'Active'
GROUP BY pr.pregnancy_id, p.patient_id
ORDER BY pr.expected_delivery_date;

CREATE OR REPLACE VIEW v_high_risk_pregnancies AS
SELECT * FROM v_active_pregnancies WHERE risk_level = 'High';

CREATE OR REPLACE VIEW v_birth_register AS
SELECT d.delivery_id,
       d.delivery_date::DATE                           AS birth_date,
       m.first_name || ' ' || m.last_name              AS mother,
       COALESCE(b.first_name || ' ' || b.last_name, '-') AS baby,
       n.sex, n.birth_weight_kg, n.apgar_score, n.outcome, d.delivery_type,
       COALESCE('Dr. ' || doc.last_name, '-')          AS doctor
FROM deliveries d
JOIN pregnancies pr ON pr.pregnancy_id = d.pregnancy_id
JOIN patients m     ON m.patient_id = pr.patient_id
JOIN newborns n     ON n.delivery_id = d.delivery_id
LEFT JOIN patients b   ON b.patient_id = n.patient_id
LEFT JOIN doctors doc  ON doc.doctor_id = d.doctor_id
ORDER BY d.delivery_date DESC;

CREATE OR REPLACE VIEW v_vaccines_due AS
SELECT i.immunisation_id,
       p.patient_id,
       p.first_name || ' ' || p.last_name AS child,
       v.name                             AS vaccine,
       i.due_date,
       CASE WHEN i.due_date < CURRENT_DATE        THEN 'Overdue'
            WHEN i.due_date <= CURRENT_DATE + 14  THEN 'Due soon'
            ELSE 'Upcoming' END           AS status
FROM immunisations i
JOIN patients p ON p.patient_id = i.patient_id
JOIN vaccines v ON v.vaccine_id = i.vaccine_id
WHERE i.given_date IS NULL AND p.is_active
ORDER BY i.due_date, child;

CREATE OR REPLACE VIEW v_dashboard AS
SELECT (SELECT COUNT(*) FROM patients WHERE is_active)                                   AS patients,
       (SELECT COUNT(*) FROM appointments
         WHERE appointment_date = CURRENT_DATE AND status = 'Scheduled')                 AS appointments_today,
       (SELECT COUNT(*) FROM pregnancies WHERE status = 'Active')                        AS active_pregnancies,
       (SELECT COUNT(*) FROM pregnancies WHERE status = 'Active' AND risk_level = 'High') AS high_risk_pregnancies,
       (SELECT COUNT(*) FROM newborns n JOIN deliveries d ON d.delivery_id = n.delivery_id
         WHERE n.outcome = 'Live birth'
           AND EXTRACT(YEAR FROM d.delivery_date) = EXTRACT(YEAR FROM CURRENT_DATE))     AS births_this_year,
       (SELECT COUNT(*) FROM v_vaccines_due WHERE status = 'Overdue')                    AS overdue_vaccines,
       (SELECT COUNT(*) FROM medications WHERE stock_quantity <= reorder_level)          AS low_stock_medicines;

-- 11. Sample data (only when there are no pregnancies yet), built through the real procedures
DO $$
DECLARE
    v_m1 INT; v_m2 INT; v_m3 INT; v_m4 INT;
    v_p1 INT; v_p2 INT; v_p3 INT; v_p4 INT;
    v_baby INT;
BEGIN
    IF EXISTS (SELECT 1 FROM pregnancies) THEN
        RETURN;
    END IF;

    INSERT INTO patients(first_name,last_name,gender,date_of_birth,phone,address,blood_group)
    VALUES ('Mariama','Kargbo','Female','1996-05-02','+23276111001','Freetown','B+') RETURNING patient_id INTO v_m1;
    INSERT INTO patients(first_name,last_name,gender,date_of_birth,phone,address,blood_group)
    VALUES ('Isatu','Conteh','Female', CURRENT_DATE - (17*365 + 100),'+23276111002','Bo','O+') RETURNING patient_id INTO v_m2;
    INSERT INTO patients(first_name,last_name,gender,date_of_birth,phone,address,blood_group)
    VALUES ('Aminata','Koroma','Female','1994-09-21','+23276111003','Kenema','A+') RETURNING patient_id INTO v_m3;
    INSERT INTO patients(first_name,last_name,gender,date_of_birth,phone,address,blood_group)
    VALUES ('Hawa','Bangura','Female','1992-01-15','+23276111004','Makeni','O-') RETURNING patient_id INTO v_m4;

    CALL sp_register_pregnancy(v_m1, CURRENT_DATE - 24*7, 2, v_p1);
    CALL sp_record_antenatal_visit(v_p1, CURRENT_DATE - 14, 64.5, 112, 72, 11.4, 'Routine visit, all well');

    CALL sp_register_pregnancy(v_m2, CURRENT_DATE - 30*7, 1, v_p2);
    CALL sp_record_antenatal_visit(v_p2, CURRENT_DATE - 7, 58.0, 150, 95, 10.2, 'Headache reported - review urgently');

    CALL sp_register_pregnancy(v_m3, CURRENT_DATE - (280 + 56), 3, v_p3);
    CALL sp_record_delivery(v_p3, 1, (CURRENT_DATE - 56)::TIMESTAMP + INTERVAL '9 hours',
                            'Normal', NULL, 'Fatu', 'Female', 3.2, 9, 'Live birth', v_baby);
    UPDATE immunisations SET given_date = due_date
     WHERE patient_id = v_baby AND due_date <= CURRENT_DATE - 10;

    CALL sp_register_pregnancy(v_m4, CURRENT_DATE - (280 + 84), 1, v_p4);
    CALL sp_record_delivery(v_p4, 1, (CURRENT_DATE - 84)::TIMESTAMP + INTERVAL '14 hours',
                            'Caesarean', 'Prolonged labour', 'Mohamed', 'Male', 2.3, 7, 'Live birth', v_baby);
    UPDATE immunisations SET given_date = due_date
     WHERE patient_id = v_baby AND due_date <= CURRENT_DATE - 30;
END;
$$;
