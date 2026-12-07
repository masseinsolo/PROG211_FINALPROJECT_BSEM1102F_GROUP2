import hashlib
import hmac
import os

from models.account import StaffAccount


class AuthError(Exception):
    """A sign-in or registration problem that is safe to show to the user."""


class PasswordHasher:
    """Salted PBKDF2-SHA256. Only the hash is stored; the password never is."""

    ITERATIONS = 310_000

    @staticmethod
    def hash(password):
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PasswordHasher.ITERATIONS)
        return f"pbkdf2${PasswordHasher.ITERATIONS}${salt.hex()}${digest.hex()}"

    @staticmethod
    def verify(password, stored):
        try:
            scheme, iterations, salt, expected = stored.split("$")
            if scheme != "pbkdf2":
                return False
            digest = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                         bytes.fromhex(salt), int(iterations))
            return hmac.compare_digest(digest.hex(), expected)
        except (ValueError, AttributeError):
            return False


class AuthService:
    """Registration, sign-in, lockout and password changes."""

    ACCESS_CODE_KEY = "access_code_hash"
    FAKE_HASH = PasswordHasher.hash("not-a-real-password")

    def __init__(self, db):
        self.db = db

    def is_first_run(self):
        return self.db.query("SELECT COUNT(*) AS n FROM users WHERE email IS NOT NULL")[0]["n"] == 0

    def departments(self):
        return self.db.query("SELECT department_id, name FROM departments ORDER BY name")

    def register(self, account, password, access_code):
        first = self.is_first_run()
        problems = StaffAccount.password_problems(password, account.username)
        if problems:
            raise AuthError("Password needs: " + ", ".join(problems) + ".")
        if len(access_code.strip()) < 6:
            raise AuthError("The hospital access code must be at least 6 characters.")
        if first:
            role = "admin"
        else:
            stored = self.db.query("SELECT setting_value FROM security_settings WHERE setting_key = %s",
                                   (self.ACCESS_CODE_KEY,))
            if not stored or not PasswordHasher.verify(access_code.strip(), stored[0]["setting_value"]):
                self.db.query("INSERT INTO login_log(username, event, detail) VALUES (%s, 'Failed registration', 'Wrong access code')",
                              (account.username,))
                raise AuthError("The hospital access code is not correct.")
            role = "doctor"
        try:
            rows = self.db.call("sp_register_staff", (
                account.username, PasswordHasher.hash(password), account.first_name,
                account.last_name, account.gender, account.date_of_birth, account.national_id,
                account.license_number, account.qualification, account.specialization,
                account.department_id, account.phone, account.email, role, None))
        except Exception as error:
            raise AuthError(str(error).strip().split("\n")[0]) from None
        if first:
            self.db.query(
                "INSERT INTO security_settings(setting_key, setting_value) VALUES (%s, %s) "
                "ON CONFLICT (setting_key) DO UPDATE SET setting_value = EXCLUDED.setting_value",
                (self.ACCESS_CODE_KEY, PasswordHasher.hash(access_code.strip())))
        return rows[0]["p_user_id"]

    def login(self, identifier, password):
        identifier = (identifier or "").strip()
        rows = self.db.query(
            """SELECT u.user_id, u.username, u.password_hash, u.role, u.is_active, u.last_login,
                      u.locked_until IS NOT NULL AND u.locked_until > NOW() AS locked,
                      CEIL(EXTRACT(EPOCH FROM (u.locked_until - NOW())) / 60)::INT AS minutes_left,
                      d.doctor_id, d.first_name, d.last_name, d.specialization
               FROM users u LEFT JOIN doctors d ON d.user_id = u.user_id
               WHERE LOWER(u.username) = LOWER(%s) OR LOWER(u.email) = LOWER(%s)""",
            (identifier, identifier))
        if not rows:
            PasswordHasher.verify(password, self.FAKE_HASH)
            self.db.call("sp_login_failed", (identifier[:100],))
            raise AuthError("Wrong username or password.")
        user = rows[0]
        if user["locked"]:
            raise AuthError(f"Too many failed attempts. This account is locked for "
                            f"{max(user['minutes_left'], 1)} more minute(s).")
        if not PasswordHasher.verify(password, user["password_hash"]):
            self.db.call("sp_login_failed", (user["username"],))
            raise AuthError("Wrong username or password.")
        if not user["is_active"]:
            raise AuthError("This account is disabled. Please contact the administrator.")
        if user["doctor_id"] is None:
            raise AuthError("This account has no doctor profile.")
        self.db.call("sp_login_ok", (user["user_id"],))
        user.pop("password_hash")
        return user

    def log_event(self, username, event, detail=None):
        self.db.query("INSERT INTO login_log(username, event, detail) VALUES (%s, %s, %s)",
                      (username, event, detail))

    def profile(self, user_id):
        return self.db.query(
            """SELECT d.first_name, d.last_name, u.username, u.role, u.email, d.phone,
                      d.license_number, d.qualification, d.specialization,
                      dep.name AS department, d.gender, d.date_of_birth, u.last_login,
                      u.password_changed_at
               FROM users u JOIN doctors d ON d.user_id = u.user_id
               LEFT JOIN departments dep ON dep.department_id = d.department_id
               WHERE u.user_id = %s""", (user_id,))[0]

    def change_password(self, user_id, username, old, new):
        row = self.db.query("SELECT password_hash FROM users WHERE user_id = %s", (user_id,))[0]
        if not PasswordHasher.verify(old, row["password_hash"]):
            raise AuthError("Your current password is not correct.")
        problems = StaffAccount.password_problems(new, username)
        if problems:
            raise AuthError("Password needs: " + ", ".join(problems) + ".")
        if PasswordHasher.verify(new, row["password_hash"]):
            raise AuthError("Choose a password different from the current one.")
        self.db.call("sp_change_password", (user_id, PasswordHasher.hash(new)))
