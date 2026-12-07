from PyQt6.QtCore import QDate, QTime
from PyQt6.QtWidgets import (QComboBox, QDateEdit, QFormLayout, QHBoxLayout,
                             QLineEdit, QPushButton, QTimeEdit, QVBoxLayout, QWidget)

from gui.helpers import select_current_doctor, confirm, fill_from_dicts, make_table, show_error, show_info
from models.appointment import Appointment


class AppointmentsTab(QWidget):
    """Book and cancel appointments (uses stored procedures)."""

    def __init__(self, patient_service, clinic_service):
        super().__init__()
        self.patients = patient_service
        self.clinic = clinic_service
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.patient_box = QComboBox()
        self.doctor_box = QComboBox()
        self.date_edit = QDateEdit(QDate.currentDate().addDays(1))
        self.date_edit.setCalendarPopup(True)
        self.time_edit = QTimeEdit(QTime(9, 0))
        self.reason = QLineEdit()

        form = QFormLayout()
        form.addRow("Patient", self.patient_box)
        form.addRow("Doctor", self.doctor_box)
        form.addRow("Date", self.date_edit)
        form.addRow("Time", self.time_edit)
        form.addRow("Reason", self.reason)

        book = QPushButton("Book appointment")
        book.clicked.connect(self.on_book)
        cancel = QPushButton("Cancel selected")
        cancel.clicked.connect(self.on_cancel)
        buttons = QHBoxLayout()
        buttons.addWidget(book)
        buttons.addWidget(cancel)

        self.table = make_table()
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.table)

    def refresh(self):
        self.patient_box.clear()
        for p in self.patients.load_all():
            self.patient_box.addItem(p.full_name, p.patient_id)
        self.doctor_box.clear()
        for d in self.clinic.load_doctors():
            self.doctor_box.addItem(d.get_summary(), d.doctor_id)
        select_current_doctor(self.doctor_box)
        fill_from_dicts(self.table, self.clinic.list_appointments())

    def on_book(self):
        if self.patient_box.currentData() is None or self.doctor_box.currentData() is None:
            return show_error(self, "Register a patient and a doctor first.")
        appt = Appointment(self.patient_box.currentData(), self.doctor_box.currentData(),
                           self.date_edit.date().toPyDate(),
                           self.time_edit.time().toPyTime(), self.reason.text())
        try:
            self.clinic.book_appointment(appt)
            self.reason.clear()
            self.refresh()
            show_info(self, "Appointment booked.")
        except Exception as error:
            show_error(self, error)

    def on_cancel(self):
        row = self.table.currentRow()
        if row < 0:
            return show_error(self, "Select an appointment first.")
        appointment_id = int(self.table.item(row, 0).text())
        if confirm(self, "Cancel this appointment?"):
            try:
                self.clinic.cancel_appointment(appointment_id)
                self.refresh()
            except Exception as error:
                show_error(self, error)
