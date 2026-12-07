from PyQt6.QtWidgets import (QComboBox, QFormLayout, QLabel, QLineEdit,
                             QPushButton, QSpinBox, QVBoxLayout, QWidget)

from gui.helpers import select_current_doctor, fill_from_dicts, make_table, show_error, show_info
from models.allergy_guard import AllergyGuard
from models.medical_record import MedicalRecord


class RecordsTab(QWidget):
    """Write a consultation (with optional prescription) and view history."""

    def __init__(self, patient_service, clinic_service):
        super().__init__()
        self.patients = patient_service
        self.clinic = clinic_service
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.patient_box = QComboBox()
        self.patient_box.currentIndexChanged.connect(self.show_history)
        self.patient_box.currentIndexChanged.connect(self.update_warning)
        self.doctor_box = QComboBox()
        self.symptoms = QLineEdit()
        self.diagnosis = QLineEdit()
        self.notes = QLineEdit()
        self.medication_box = QComboBox()
        self.medication_box.currentIndexChanged.connect(self.update_warning)
        self.warning = QLabel()
        self.warning.setWordWrap(True)
        self.warning.setStyleSheet("color: #b00020; font-weight: bold;")
        self.dosage = QLineEdit()
        self.dosage.setPlaceholderText("e.g. 500mg")
        self.frequency = QLineEdit()
        self.frequency.setPlaceholderText("e.g. 3 times daily")
        self.days = QSpinBox()
        self.days.setRange(1, 365)
        self.quantity = QSpinBox()
        self.quantity.setRange(1, 1000)

        form = QFormLayout()
        for label, widget in [("Patient", self.patient_box), ("Doctor", self.doctor_box),
                              ("Symptoms", self.symptoms), ("Diagnosis", self.diagnosis),
                              ("Treatment notes", self.notes),
                              ("Medication", self.medication_box), ("Dosage", self.dosage),
                              ("Frequency", self.frequency), ("Duration (days)", self.days),
                              ("Quantity", self.quantity)]:
            form.addRow(label, widget)

        save = QPushButton("Save consultation")
        save.clicked.connect(self.on_save)
        self.table = make_table()
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.warning)
        layout.addWidget(save)
        layout.addWidget(self.table)

    def refresh(self):
        self.patient_box.blockSignals(True)
        self.patient_box.clear()
        for p in self.patients.load_all():
            self.patient_box.addItem(p.full_name, p.patient_id)
        self.patient_box.blockSignals(False)
        self.doctor_box.clear()
        for d in self.clinic.load_doctors():
            self.doctor_box.addItem(d.get_summary(), d.doctor_id)
        select_current_doctor(self.doctor_box)
        self.medication_box.clear()
        self.medication_box.addItem("(none)", None)
        for m in self.clinic.list_medications():
            self.medication_box.addItem(m["name"], m)
        self.show_history()
        self.update_warning()

    def show_history(self):
        patient_id = self.patient_box.currentData()
        rows = self.clinic.patient_history(patient_id) if patient_id else []
        fill_from_dicts(self.table, rows)

    def update_warning(self):
        patient = self.patients.get(self.patient_box.currentData())
        medication = self.medication_box.currentData()
        message = None
        if patient and medication:
            message = AllergyGuard.conflict(patient.allergies, medication["name"],
                                            medication["drug_class"])
        self.warning.setText(f"ALLERGY ALERT: {message}" if message else "")

    def on_save(self):
        try:
            record = MedicalRecord(self.patient_box.currentData(),
                                   self.doctor_box.currentData(), self.diagnosis.text(),
                                   self.symptoms.text(), self.notes.text())
            prescription = None
            medication = self.medication_box.currentData()
            if medication is not None:
                prescription = (medication["medication_id"], self.dosage.text(),
                                self.frequency.text(), self.days.value(),
                                self.quantity.value())
            self.clinic.add_record(record, prescription)
            self.diagnosis.clear()
            self.symptoms.clear()
            self.notes.clear()
            self.show_history()
            show_info(self, "Consultation saved.")
        except Exception as error:
            show_error(self, str(error).strip().split("\n")[0])
