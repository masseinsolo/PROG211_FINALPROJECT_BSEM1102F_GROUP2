-- =====================================================================
-- STAFF ACCOUNTS & SECURITY - SaloneCare
-- Doctor registration, login, lockout and login history.
-- Passwords are NEVER stored: only a salted PBKDF2 hash (made by the app).
-- Safe to run more than once. Requires schema.sql first.
-- =====================================================================

-- 1. Extra account columns
ALTER TABLE users ADD COLUMN IF NOT EXISTS email               VARCHAR(100);
ALTER TABLE users ADD COLUMN IF NOT EXISTS failed_attempts     INT NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN IF NOT EXISTS locked_until        TIMESTAMP;
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login          TIMESTAMP;
ALTER TABLE users ADD COLUMN IF NOT EXISTS password_changed_at TIMESTAMP DEFAULT NOW();
CREATE UNIQUE INDEX IF NOT EXISTS ux_users_email ON users (LOWER(email));

-- 2. Extra doctor details a hospital must hold
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS license_number VARCHAR(30);
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS date_of_birth  DATE;
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS gender         VARCHAR(10);
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS national_id    VARCHAR(30);
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS qualification  VARCHAR(100);
CREATE UNIQUE INDEX IF NOT EXISTS ux_doctors_license ON doctors (UPPER(license_number));
CREATE UNIQUE INDEX IF NOT EXISTS ux_doctors_national_id ON doctors (UPPER(national_id));

-- 3. Hospital settings (holds the hashed hospital access code)
CREATE TABLE IF NOT EXISTS security_settings (
    setting_key   VARCHAR(50) PRIMARY KEY,
    setting_value TEXT NOT NULL
);

-- 4. Login history
CREATE TABLE IF NOT EXISTS login_log (
    log_id    SERIAL PRIMARY KEY,
    username  VARCHAR(100),
    event     VARCHAR(30) NOT NULL,
    detail    TEXT,
    logged_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 5. Register a doctor account (user + doctor profile in one step)
CREATE OR REPLACE PROCEDURE sp_register_staff(
    p_username VARCHAR, p_password_hash VARCHAR, p_first VARCHAR, p_last VARCHAR,
    p_gender VARCHAR, p_dob DATE, p_national_id VARCHAR, p_license VARCHAR,
    p_qualification VARCHAR, p_specialization VARCHAR, p_department_id INT,
    p_phone VARCHAR, p_email VARCHAR, p_role VARCHAR,
    INOUT p_user_id INT DEFAULT NULL)
LANGUAGE plpgsql AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM users WHERE LOWER(username) = LOWER(p_username)) THEN
        RAISE EXCEPTION 'That username is already taken.';
    END IF;
    IF EXISTS (SELECT 1 FROM users WHERE LOWER(email) = LOWER(p_email))
       OR EXISTS (SELECT 1 FROM doctors WHERE LOWER(email) = LOWER(p_email)) THEN
        RAISE EXCEPTION 'An account with that email already exists.';
    END IF;
    IF EXISTS (SELECT 1 FROM doctors WHERE UPPER(license_number) = UPPER(p_license)) THEN
        RAISE EXCEPTION 'That medical licence number is already registered.';
    END IF;
    IF EXISTS (SELECT 1 FROM doctors WHERE UPPER(national_id) = UPPER(p_national_id)) THEN
        RAISE EXCEPTION 'That national ID is already registered.';
    END IF;

    INSERT INTO users(username, password_hash, role, email)
    VALUES (LOWER(p_username), p_password_hash, p_role, LOWER(p_email))
    RETURNING user_id INTO p_user_id;

    INSERT INTO doctors(user_id, department_id, first_name, last_name, specialization,
                        phone, email, license_number, date_of_birth, gender,
                        national_id, qualification)
    VALUES (p_user_id, p_department_id, p_first, p_last, p_specialization,
            p_phone, LOWER(p_email), UPPER(p_license), p_dob, p_gender,
            UPPER(p_national_id), p_qualification);

    INSERT INTO login_log(username, event, detail)
    VALUES (LOWER(p_username), 'Registered', 'New ' || p_role || ' account');
END;
$$;

-- 6. Failed login: count it and lock the account for 15 minutes after 5 failures
CREATE OR REPLACE PROCEDURE sp_login_failed(p_username VARCHAR)
LANGUAGE plpgsql AS $$
DECLARE
    v_user   users%ROWTYPE;
    v_count  INT;
BEGIN
    SELECT * INTO v_user FROM users WHERE LOWER(username) = LOWER(p_username);
    IF NOT FOUND THEN
        INSERT INTO login_log(username, event, detail)
        VALUES (LEFT(p_username, 100), 'Failed login', 'Unknown username');
        RETURN;
    END IF;
    v_count := CASE WHEN v_user.locked_until IS NOT NULL AND v_user.locked_until < NOW()
                    THEN 1 ELSE v_user.failed_attempts + 1 END;
    UPDATE users
       SET failed_attempts = v_count,
           locked_until    = CASE WHEN v_count >= 5 THEN NOW() + INTERVAL '15 minutes'
                                  ELSE locked_until END
     WHERE user_id = v_user.user_id;
    INSERT INTO login_log(username, event, detail)
    VALUES (v_user.username, CASE WHEN v_count >= 5 THEN 'Account locked' ELSE 'Failed login' END,
            'Attempt ' || v_count);
END;
$$;

-- 7. Successful login: reset the counter and remember when
CREATE OR REPLACE PROCEDURE sp_login_ok(p_user_id INT)
LANGUAGE plpgsql AS $$
DECLARE
    v_username TEXT;
BEGIN
    UPDATE users SET failed_attempts = 0, locked_until = NULL, last_login = NOW()
     WHERE user_id = p_user_id
    RETURNING username INTO v_username;
    INSERT INTO login_log(username, event) VALUES (v_username, 'Login');
END;
$$;

-- 8. Change a password (the app passes the new hash)
CREATE OR REPLACE PROCEDURE sp_change_password(p_user_id INT, p_new_hash VARCHAR)
LANGUAGE plpgsql AS $$
DECLARE
    v_username TEXT;
BEGIN
    UPDATE users SET password_hash = p_new_hash, password_changed_at = NOW(),
                     failed_attempts = 0, locked_until = NULL
     WHERE user_id = p_user_id
    RETURNING username INTO v_username;
    INSERT INTO login_log(username, event) VALUES (v_username, 'Password changed');
END;
$$;
