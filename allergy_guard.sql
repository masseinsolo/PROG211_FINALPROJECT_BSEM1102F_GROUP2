-- =====================================================================
-- ALLERGY GUARD - SaloneCare's safety feature
-- Stops a patient being prescribed a medicine they are allergic to.
-- Safe to run more than once. Requires schema.sql to be loaded first.
-- =====================================================================

-- 1. Give every medicine a drug family (e.g. Amoxicillin belongs to the Penicillin family)
ALTER TABLE medications ADD COLUMN IF NOT EXISTS drug_class VARCHAR(50);

INSERT INTO medications(name, dosage_form, stock_quantity, reorder_level, unit_price) VALUES
 ('Ibuprofen 400mg','Tablet',300,50,0.15),
 ('Cotrimoxazole 480mg','Tablet',250,50,0.20)
ON CONFLICT (name) DO NOTHING;

UPDATE medications
SET drug_class = CASE name
        WHEN 'Paracetamol 500mg'        THEN 'Analgesic'
        WHEN 'Amoxicillin 250mg'        THEN 'Penicillin'
        WHEN 'Artemether-Lumefantrine'  THEN 'Antimalarial'
        WHEN 'Ibuprofen 400mg'          THEN 'NSAID'
        WHEN 'Cotrimoxazole 480mg'      THEN 'Sulfa'
        ELSE drug_class
    END
WHERE drug_class IS NULL;

-- 2. Function: returns a warning text if the medicine conflicts with the patient's allergies
CREATE OR REPLACE FUNCTION fn_allergy_conflict(p_patient_id INT, p_medication_id INT)
RETURNS TEXT
LANGUAGE plpgsql STABLE AS $$
DECLARE
    v_allergies TEXT;
    v_name      TEXT;
    v_class     TEXT;
BEGIN
    SELECT LOWER(COALESCE(allergies, '')) INTO v_allergies
      FROM patients WHERE patient_id = p_patient_id;
    SELECT name, LOWER(COALESCE(drug_class, '')) INTO v_name, v_class
      FROM medications WHERE medication_id = p_medication_id;

    IF v_allergies <> '' AND (
           POSITION(LOWER(SPLIT_PART(v_name, ' ', 1)) IN v_allergies) > 0
        OR (v_class <> '' AND POSITION(v_class IN v_allergies) > 0)) THEN
        RETURN v_name || ' (' || COALESCE(NULLIF(v_class, ''), 'same family')
               || ') conflicts with the recorded allergy: ' || v_allergies;
    END IF;
    RETURN NULL;
END;
$$;

-- 3. Trigger: refuses to save a prescription that fails the check
CREATE OR REPLACE FUNCTION fn_allergy_guard() RETURNS TRIGGER AS $$
DECLARE
    v_patient_id INT;
    v_message    TEXT;
BEGIN
    SELECT patient_id INTO v_patient_id
      FROM medical_records WHERE record_id = NEW.record_id;
    v_message := fn_allergy_conflict(v_patient_id, NEW.medication_id);
    IF v_message IS NOT NULL THEN
        RAISE EXCEPTION 'ALLERGY ALERT: %', v_message;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_allergy_guard ON prescriptions;
CREATE TRIGGER trg_allergy_guard
BEFORE INSERT ON prescriptions
FOR EACH ROW EXECUTE FUNCTION fn_allergy_guard();

-- 4. View: a "do not prescribe" list for every patient with allergies
CREATE OR REPLACE VIEW v_do_not_prescribe AS
SELECT p.patient_id,
       p.first_name || ' ' || p.last_name AS patient,
       p.allergies,
       m.name       AS unsafe_medication,
       m.drug_class
FROM patients p
JOIN medications m ON fn_allergy_conflict(p.patient_id, m.medication_id) IS NOT NULL
WHERE p.is_active AND COALESCE(p.allergies, '') <> ''
ORDER BY p.last_name, m.name;
