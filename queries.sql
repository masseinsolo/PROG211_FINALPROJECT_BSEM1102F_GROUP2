-- =====================================================================
-- SQL QUERIES USED IN SALONECARE (Database Systems brief, Task 3)
-- Run in psql:  \i database/queries.sql      (all are read-only except section 1)
-- =====================================================================

-- 1. CRUD ------------------------------------------------------------
-- CREATE
INSERT INTO patients(first_name,last_name,gender,date_of_birth,phone,blood_group)
VALUES ('Test','Patient','Male','1990-05-05','+23276111111','A+') RETURNING patient_id;
-- READ
SELECT patient_id, first_name, last_name, blood_group FROM patients WHERE last_name = 'Patient';
-- UPDATE (the updated_at trigger fills in the time)
UPDATE patients SET phone = '+23276222222' WHERE last_name = 'Patient';
-- DELETE (soft delete is what the app does; this is the real delete for the demo)
DELETE FROM patients WHERE last_name = 'Patient';

-- 2. SELECT with WHERE, ORDER BY, LIKE ---------------------------------
SELECT first_name, last_name, gender, date_of_birth FROM patients
 WHERE is_active AND last_name ILIKE 'S%' ORDER BY last_name, first_name;

-- 3. JOINS ------------------------------------------------------------
-- Appointments with patient and doctor names (INNER JOIN x3)
SELECT a.appointment_date, a.appointment_time, p.first_name || ' ' || p.last_name AS patient,
       d.first_name || ' ' || d.last_name AS doctor, a.status
  FROM appointments a
  JOIN patients p ON p.patient_id = a.patient_id
  JOIN doctors  d ON d.doctor_id  = a.doctor_id
 ORDER BY a.appointment_date, a.appointment_time;

-- Patients who have NEVER had a consultation (LEFT JOIN + IS NULL)
SELECT p.patient_id, p.first_name, p.last_name
  FROM patients p LEFT JOIN medical_records r ON r.patient_id = p.patient_id
 WHERE r.record_id IS NULL;

-- 4. AGGREGATES, GROUP BY, HAVING --------------------------------------
SELECT d.name AS department, COUNT(doc.doctor_id) AS doctors
  FROM departments d LEFT JOIN doctors doc ON doc.department_id = d.department_id
 GROUP BY d.name ORDER BY doctors DESC;

SELECT gender, COUNT(*) AS patients, ROUND(AVG(EXTRACT(YEAR FROM AGE(date_of_birth)))) AS avg_age
  FROM patients GROUP BY gender HAVING COUNT(*) >= 1;

-- 5. SUBQUERIES ---------------------------------------------------------
-- Medicines priced above the average price
SELECT name, unit_price FROM medications
 WHERE unit_price > (SELECT AVG(unit_price) FROM medications) ORDER BY unit_price DESC;
-- Patients with at least one scheduled appointment
SELECT first_name, last_name FROM patients
 WHERE patient_id IN (SELECT patient_id FROM appointments WHERE status = 'Scheduled');

-- 6. VIEWS (each one is a saved query used by a screen) -----------------
SELECT * FROM v_patient_summary;
SELECT * FROM v_upcoming_appointments;
SELECT * FROM v_low_stock_medications;
SELECT * FROM v_doctor_workload;
SELECT * FROM v_active_pregnancies;
SELECT * FROM v_high_risk_pregnancies;
SELECT * FROM v_birth_register;
SELECT * FROM v_vaccines_due;
SELECT * FROM v_do_not_prescribe;
SELECT * FROM v_dashboard;

-- 7. FUNCTION and ALLERGY GUARD ----------------------------------------
SELECT * FROM fn_get_patient_history(1);
SELECT fn_allergy_conflict(1, 2);   -- patient 1 (Penicillin allergy) vs Amoxicillin

-- 8. Windows / dates -----------------------------------------------------
SELECT first_name, last_name, EXTRACT(YEAR FROM AGE(date_of_birth)) AS age,
       RANK() OVER (ORDER BY date_of_birth) AS oldest_first
  FROM patients;

-- 9. Audit and security --------------------------------------------------
SELECT table_name, operation, record_id, changed_by, changed_at
  FROM audit_log ORDER BY log_id DESC LIMIT 10;
SELECT event, COUNT(*) FROM login_log GROUP BY event ORDER BY 2 DESC;

-- 10. Index proof: PostgreSQL chooses the index when the table is big enough
EXPLAIN SELECT * FROM appointments WHERE doctor_id = 1 AND appointment_date >= CURRENT_DATE;
