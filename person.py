import re
from abc import ABC, abstractmethod


class Person(ABC):
    """Abstract base class for every human in the system."""

    _total_created = 0

    def __init__(self, first_name, last_name, phone=""):
        self.first_name = first_name
        self.last_name = last_name
        self.phone = phone
        Person._total_created += 1

    @property
    def first_name(self):
        return self.__first_name

    @first_name.setter
    def first_name(self, value):
        if not value or not value.strip():
            raise ValueError("First name cannot be empty.")
        self.__first_name = value.strip()

    @property
    def last_name(self):
        return self.__last_name

    @last_name.setter
    def last_name(self, value):
        if not value or not value.strip():
            raise ValueError("Last name cannot be empty.")
        self.__last_name = value.strip()

    @property
    def phone(self):
        return self.__phone

    @phone.setter
    def phone(self, value):
        value = (value or "").strip()
        if not Person.validate_phone(value):
            raise ValueError("Phone must be 7-15 digits, optionally starting with +.")
        self.__phone = value

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @staticmethod
    def validate_phone(phone):
        return phone == "" or re.fullmatch(r"\+?\d{7,15}", phone) is not None

    @classmethod
    def total_created(cls):
        return Person._total_created

    @abstractmethod
    def get_role(self):
        """Return the role name, e.g. 'Patient' or 'Doctor'."""

    @abstractmethod
    def get_summary(self):
        """Return a one-line description of this person."""

    def __str__(self):
        return f"{self.get_role()}: {self.full_name}"
