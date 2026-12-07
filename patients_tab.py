from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (QComboBox, QDateEdit, QFormLayout, QHBoxLayout,
                             QLineEdit, QPushButton, QVBoxLayout, QWidget)

from gui.helpers import confirm, fill_table, make_table, show_error, show_info
from models.patient import Patient


class PatientsTab(QWidget):
    """Form + table for adding, updating, deleting and searching patients."""

    def __init__(self, service):
        super().__init__()
        self.service = service
        self.selected_id = None
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.first = QLineEdit()
        self.last = QLineEdit()
        self.gender = QComboBox()
        self.gender.addItems(Patient.GENDERS)
        self.dob = QDateEdit(QDate(2000, 1, 1))
        self.dob.setCalendarPopup(True)
        self.dob.setDisplayFormat("yyyy-MM-dd")
        self.phone = QLineEdit()
        self.phone.setPlaceholderText("+23276000000")
        self.address = QLineEdit()
        self.blood = QComboBox()
        self.blood.addItems(("",) + Patient.BLOOD_GROUPS)
        self.allergies = QLineEdit()
        self.em_name = QLineEdit()
        self.em_phone = QLineEdit()

        form = QFormLayout()
        for label, widget in [("First name", self.first), ("Last name", self.last),
                              ("Gender", self.gender), ("Date of birth", self.dob),
                              ("Phone", self.phone), ("Address", self.address),
                              ("Blood group", self.blood), ("Allergies", self.allergies),
                              ("Emergency contact", self.em_name),
                              ("Emergency phone", self.em_phone)]:
            form.addRow(label, widget)

        buttons = QHBoxLayout()
        for text, handler in [("Add", self.on_add), ("Update", self.on_update),
                              ("Delete", self.on_delete), ("Clear", self.on_clear)]:
            button = QPushButton(text)
            button.clicked.connect(handler)
            buttons.addWidget(button)

        left = QVBoxLayout()
        left.addLayout(form)
        left.addLayout(buttons)
        left.addStretch()

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name or phone...")
        self.search.textChanged.connect(self.show_filtered)
        self.table = make_table(["ID", "First name", "Last name", "Gender",
                                 "Age", "Phone", "Blood group"])
        self.table.itemSelectionChanged.connect(self.on_select)

        right = QVBoxLayout()
        right.addWidget(self.search)
        right.addWidget(self.table)

        layout = QHBoxLayout(self)
        layout.addLayout(left, 1)
        layout.addLayout(right, 2)

    def _read_form(self):
        return Patient(self.first.text(), self.last.text(), self.gender.currentText(),
                       self.dob.date().toPyDate(), self.phone.text(),
                       self.address.text(), self.blood.currentText(),
                       self.allergies.text(), self.em_name.text(),
                       self.em_phone.text(), self.selected_id)

    def refresh(self):
        self.service.load_all()
        self.show_filtered()

    def show_filtered(self):
        patients = self.service.search(self.search.text())
        fill_table(self.table, [[p.patient_id, p.first_name, p.last_name, p.gender,
                                 p.get_age(), p.phone, p.blood_group]
                                for p in patients])

    def on_add(self):
        try:
            self.selected_id = None
            self.service.add(self._read_form())
            self.on_clear()
            show_info(self, "Patient registered.")
        except Exception as error:
            show_error(self, error)

    def on_update(self):
        if self.selected_id is None:
            return show_error(self, "Select a patient in the table first.")
        try:
            self.service.update(self._read_form())
            self.show_filtered()
            show_info(self, "Patient updated.")
        except Exception as error:
            show_error(self, error)

    def on_delete(self):
        if self.selected_id is None:
            return show_error(self, "Select a patient in the table first.")
        if confirm(self, "Deactivate this patient record?"):
            try:
                self.service.delete(self.selected_id)
                self.on_clear()
            except Exception as error:
                show_error(self, error)

    def on_clear(self):
        self.selected_id = None
        for box in (self.first, self.last, self.phone, self.address,
                    self.allergies, self.em_name, self.em_phone):
            box.clear()
        self.blood.setCurrentIndex(0)
        self.table.clearSelection()
        self.refresh()

    def on_select(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            return
        patient = self.service.get(int(self.table.item(row, 0).text()))
        if patient is None:
            return
        self.selected_id = patient.patient_id
        self.first.setText(patient.first_name)
        self.last.setText(patient.last_name)
        self.gender.setCurrentText(patient.gender)
        d = patient.date_of_birth
        self.dob.setDate(QDate(d.year, d.month, d.day))
        self.phone.setText(patient.phone)
        self.address.setText(patient.address)
        self.blood.setCurrentText(patient.blood_group or "")
        self.allergies.setText(patient.allergies)
        self.em_name.setText(patient.emergency_name)
        self.em_phone.setText(patient.emergency_phone)
