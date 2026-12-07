import re
import secrets
import string
from datetime import date

from models.doctor import Doctor

COMMON_PASSWORDS = ("password", "123456", "qwerty", "letmein", "welcome", "admin",
                    "salone", "freetown", "doctor", "hospital", "iloveyou")


class StaffAccount(Doctor):
    """A doctor who can sign in. Inheritance: Person -> Doctor -> StaffAccount."""

    GENDERS = ("Male", "Female", "Other")

    def __init__(self, first_name, last_name, username, email, phone, gender,
                 date_of_birth, national_id, license_number, qualification,
                 specialization, department_id=None):
        super().__init__(first_name, last_name, specialization, phone, email, department_id)
        self.username = username
        self.email = email
        self.gender = gender
        self.date_of_birth = date_of_birth
        self.national_id = national_id
        self.license_number = license_number
        self.qualification = qualification
        if not specialization.strip():
            raise ValueError("Specialization is required.")
        if not phone:
            raise ValueError("A phone number is required.")

    @staticmethod
    def _clean(value, pattern, message):
        value = (value or "").strip()
        if not re.fullmatch(pattern, value):
            raise ValueError(message)
        return value

    @property
    def username(self):
        return self.__username

    @username.setter
    def username(self, value):
        self.__username = self._clean(
            (value or "").lower(), r"[a-z0-9._]{4,30}",
            "Username must be 4-30 characters: letters, numbers, dot or underscore.")

    @property
    def email(self):
        return self.__email

    @email.setter
    def email(self, value):
        self.__email = self._clean(value, r"[^@\s]+@[^@\s]+\.[^@\s]+",
                                   "Enter a valid email address.").lower()

    @property
    def gender(self):
        return self.__gender

    @gender.setter
    def gender(self, value):
        if value not in StaffAccount.GENDERS:
            raise ValueError("Choose a gender.")
        self.__gender = value

    @property
    def date_of_birth(self):
        return self.__date_of_birth

    @date_of_birth.setter
    def date_of_birth(self, value):
        age = (date.today() - value).days / 365.25
        if not 21 <= age <= 85:
            raise ValueError("A doctor must be between 21 and 85 years old.")
        self.__date_of_birth = value

    @property
    def national_id(self):
        return self.__national_id

    @national_id.setter
    def national_id(self, value):
        self.__national_id = self._clean(value, r"[A-Za-z0-9-]{6,20}",
                                         "National ID must be 6-20 letters or numbers.").upper()

    @property
    def license_number(self):
        return self.__license_number

    @license_number.setter
    def license_number(self, value):
        self.__license_number = self._clean(
            value, r"[A-Za-z0-9/-]{4,30}",
            "Enter your medical licence number (4-30 letters, numbers, / or -).").upper()

    @property
    def qualification(self):
        return self.__qualification

    @qualification.setter
    def qualification(self, value):
        value = (value or "").strip()
        if len(value) < 2:
            raise ValueError("Enter your medical qualification, e.g. MBChB.")
        self.__qualification = value

    @staticmethod
    def password_problems(password, username=""):
        problems = []
        if len(password) < 10:
            problems.append("at least 10 characters")
        if not re.search(r"[a-z]", password):
            problems.append("a lowercase letter")
        if not re.search(r"[A-Z]", password):
            problems.append("a capital letter")
        if not re.search(r"\d", password):
            problems.append("a number")
        if not re.search(r"[^A-Za-z0-9]", password):
            problems.append("a symbol such as ! or #")
        lowered = password.lower()
        if username and username.lower() in lowered:
            problems.append("no part of your username")
        if any(word in lowered for word in COMMON_PASSWORDS):
            problems.append("no common words like 'password'")
        return problems

    @staticmethod
    def password_strength(password):
        score = sum(bool(re.search(p, password)) for p in (r"[a-z]", r"[A-Z]", r"\d", r"[^A-Za-z0-9]"))
        score += len(password) >= 10
        score += len(password) >= 14
        return "Weak" if score <= 3 else ("Good" if score <= 5 else "Strong")

    @staticmethod
    def generate_password(length=14):
        alphabet = string.ascii_letters + string.digits + "!#$%&*?@"
        while True:
            candidate = "".join(secrets.choice(alphabet) for _ in range(length))
            if not StaffAccount.password_problems(candidate):
                return candidate

    def get_summary(self):
        return f"Dr. {self.full_name} - {self.specialization} (Licence {self.license_number})"
