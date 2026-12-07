-- =====================================================================
-- TRANSACTIONS DEMO (Database Systems brief, Task 4: BEGIN, COMMIT, ROLLBACK)
-- A transaction makes several statements succeed together or fail together.
-- Run:  psql -U postgres -d patient_db -f database/transactions_demo.sql
-- =====================================================================

-- A) COMMIT: register a patient AND book an appointment as one unit of work.
BEGIN;
CALL sp_register_patient('Demo','Commit','Female','1995-02-02','+23276333333',
                         'Freetown','B+',NULL,'Contact','+23276444444', NULL);
SELECT MAX(patient_id) AS new_id FROM patients \gset
CALL sp_book_appointment(:new_id, 1, CURRENT_DATE + 3, '09:00', 'Check-up');
COMMIT;
SELECT first_name, last_name FROM patients WHERE last_name = 'Commit';   -- 1 row (saved)

-- B) ROLLBACK: undo everything we did since BEGIN.
BEGIN;
UPDATE medications SET stock_quantity = 0;                -- oops, wrong statement!
SELECT name, stock_quantity FROM medications LIMIT 3;     -- shows 0 inside the transaction
ROLLBACK;
SELECT name, stock_quantity FROM medications LIMIT 3;     -- original stock is back

-- C) Failure rolls back automatically: Allergy Guard refuses the prescription,
--    so the whole block must be rolled back and stock is NOT deducted.
BEGIN;
INSERT INTO medical_records(patient_id, doctor_id, diagnosis)
VALUES (1, 1, 'Chest infection');
SELECT MAX(record_id) AS new_rec FROM medical_records \gset
-- The next line raises an error because patient 1 is allergic to Penicillin.
-- PostgreSQL then marks the whole transaction as failed ...
CALL sp_add_prescription(:new_rec, 2, '250mg', '3 times daily', 5, 15);
-- ... so the only thing left to do is ROLLBACK (the medical record is undone too).
ROLLBACK;
SELECT COUNT(*) AS chest_infection_records FROM medical_records WHERE diagnosis = 'Chest infection';  -- 0

-- D) SAVEPOINT: keep the first half of a transaction, undo only the second half.
BEGIN;
INSERT INTO departments(name) VALUES ('Demo Ward A');
SAVEPOINT after_a;
INSERT INTO departments(name) VALUES ('Demo Ward B');
ROLLBACK TO SAVEPOINT after_a;                -- Ward B undone, Ward A kept
COMMIT;
SELECT name FROM departments WHERE name LIKE 'Demo Ward%';   -- only Ward A

-- Clean up the demo data
DELETE FROM departments WHERE name LIKE 'Demo Ward%';
DELETE FROM patients WHERE last_name = 'Commit';
