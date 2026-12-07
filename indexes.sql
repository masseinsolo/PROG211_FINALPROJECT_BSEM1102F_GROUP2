-- =====================================================================
-- INDEXES - SaloneCare (Database Systems brief, Task 4)
-- Each index speeds up a query the application really runs.
-- Safe to run more than once. Requires schema.sql, maternity.sql, auth.sql.
-- =====================================================================
-- Foreign-key columns: PostgreSQL does NOT index these automatically, and every
-- JOIN / ON DELETE check uses them.
CREATE INDEX IF NOT EXISTS idx_appointments_patient ON appointments (patient_id);
CREATE INDEX IF NOT EXISTS idx_records_doctor       ON medical_records (doctor_id);
CREATE INDEX IF NOT EXISTS idx_prescriptions_record ON prescriptions (record_id);
CREATE INDEX IF NOT EXISTS idx_prescriptions_med    ON prescriptions (medication_id);
CREATE INDEX IF NOT EXISTS idx_patients_mother      ON patients (mother_id);
CREATE INDEX IF NOT EXISTS idx_pregnancies_patient  ON pregnancies (patient_id);
CREATE INDEX IF NOT EXISTS idx_antenatal_pregnancy  ON antenatal_visits (pregnancy_id);
CREATE INDEX IF NOT EXISTS idx_immunisations_patient ON immunisations (patient_id);

-- Partial indexes: only index the rows the screens actually look at.
CREATE INDEX IF NOT EXISTS idx_appointments_scheduled
    ON appointments (appointment_date, appointment_time) WHERE status = 'Scheduled';
CREATE INDEX IF NOT EXISTS idx_immunisations_pending
    ON immunisations (due_date) WHERE given_date IS NULL;
CREATE INDEX IF NOT EXISTS idx_patients_active
    ON patients (last_name, first_name) WHERE is_active;

-- Audit and login history are read newest-first.
CREATE INDEX IF NOT EXISTS idx_audit_changed_at ON audit_log (changed_at DESC);
CREATE INDEX IF NOT EXISTS idx_login_log_time   ON login_log (logged_at DESC);
