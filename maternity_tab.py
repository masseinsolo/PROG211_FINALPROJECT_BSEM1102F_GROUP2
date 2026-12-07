from datetime import datetime

from PyQt6.QtCore import QDate
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QComboBox, QDateEdit, QDoubleSpinBox, QFormLayout, QLabel,
                             QLineEdit, QPushButton, QSpinBox, QTabWidget, QVBoxLayout,
                             QWidget)

from gui.helpers import select_current_doctor, fill_from_dicts, make_table, show_error, show_info
from models.newborn import Newborn
from models.pregnancy import Pregnancy

RED = "color: #b00020; font-weight: bold;"


def first_line(error):
    return str(error).strip().split("\n")[0]


class MaternityTab(QWidget):
    """Pregnancy registration, antenatal visits and childbirth on one screen."""

    DELIVERY_TYPES = ("Normal", "Caesarean", "Assisted")
    OUTCOMES = ("Live birth", "Stillbirth")

    def __init__(self, clinic_service, maternity_service):
        super().__init__()
        self.clinic = clinic_service
        self.maternity = maternity_service
        self._build_ui()
        self.refresh()

    def _date_box(self, days_back=0):
        box = QDateEdit(QDate.currentDate().addDays(-days_back))
        box.setCalendarPopup(True)
        return box

    def _spin(self, low, high, value, decimals=None, step=None):
        box = QSpinBox() if decimals is None else QDoubleSpinBox()
        if decimals is not None:
            box.setDecimals(decimals)
            box.setSingleStep(step or 0.1)
        box.setRange(low, high)
        box.setValue(value)
        return box

    def _panel(self, rows, button_text, handler, note=None):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        form = QFormLayout()
        for label, widget in rows:
            form.addRow(label, widget)
        layout.addLayout(form)
        if note is not None:
            layout.addWidget(note)
        button = QPushButton(button_text)
        button.clicked.connect(handler)
        layout.addWidget(button)
        return panel

    def _build_ui(self):
        self.mother_box = QComboBox()
        self.lmp_edit = self._date_box(days_back=84)
        self.lmp_edit.dateChanged.connect(self.update_preview)
        self.gravida = self._spin(1, 20, 1)
        self.gravida.valueChanged.connect(self.update_preview)
        self.preview = QLabel()

        self.visit_box = QComboBox()
        self.visit_date = self._date_box()
        self.weight = self._spin(30, 200, 60, decimals=1)
        self.systolic = self._spin(60, 250, 110)
        self.diastolic = self._spin(40, 150, 70)
        self.haemoglobin = self._spin(3, 20, 11, decimals=1)
        for box in (self.systolic, self.diastolic, self.haemoglobin):
            box.valueChanged.connect(self.update_vitals_alert)
        self.visit_notes = QLineEdit()
        self.vitals_alert = QLabel()
        self.vitals_alert.setStyleSheet(RED)
        self.vitals_alert.setWordWrap(True)

        self.delivery_box = QComboBox()
        self.doctor_box = QComboBox()
        self.delivery_type = QComboBox()
        self.delivery_type.addItems(MaternityTab.DELIVERY_TYPES)
        self.delivery_date = self._date_box()
        self.complications = QLineEdit()
        self.baby_name = QLineEdit()
        self.baby_name.setPlaceholderText("Baby's first name (optional)")
        self.baby_sex = QComboBox()
        self.baby_sex.addItems(("Female", "Male"))
        self.baby_weight = self._spin(0.5, 7, 3.2, decimals=2)
        self.apgar = self._spin(0, 10, 9)
        self.outcome = QComboBox()
        self.outcome.addItems(MaternityTab.OUTCOMES)

        self.forms = QTabWidget()
        self.forms.addTab(self._panel(
            [("Mother", self.mother_box), ("Last menstrual period", self.lmp_edit),
             ("Number of pregnancies", self.gravida)],
            "Register pregnancy", self.on_register, self.preview), "1. Register pregnancy")
        self.forms.addTab(self._panel(
            [("Mother", self.visit_box), ("Visit date", self.visit_date),
             ("Weight (kg)", self.weight), ("Blood pressure (top)", self.systolic),
             ("Blood pressure (bottom)", self.diastolic),
             ("Haemoglobin (g/dL)", self.haemoglobin), ("Notes", self.visit_notes)],
            "Save antenatal visit", self.on_visit, self.vitals_alert), "2. Antenatal visit")
        self.forms.addTab(self._panel(
            [("Mother", self.delivery_box), ("Doctor", self.doctor_box),
             ("Delivery type", self.delivery_type), ("Delivery date", self.delivery_date),
             ("Complications", self.complications), ("Baby's name", self.baby_name),
             ("Baby's sex", self.baby_sex), ("Birth weight (kg)", self.baby_weight),
             ("Apgar score (0-10)", self.apgar), ("Outcome", self.outcome)],
            "Record delivery", self.on_deliver), "3. Childbirth")

        self.table = make_table()
        layout = QVBoxLayout(self)
        layout.addWidget(self.forms)
        layout.addWidget(QLabel("Active pregnancies (high risk shown in red)"))
        layout.addWidget(self.table)

    def refresh(self):
        self.mother_box.clear()
        for m in self.maternity.eligible_mothers():
            self.mother_box.addItem(m["name"], m["patient_id"])
        for box in (self.visit_box, self.delivery_box):
            box.clear()
            for option in self.maternity.pregnancy_options():
                box.addItem(option["mother"], option)
        self.doctor_box.clear()
        for d in self.clinic.load_doctors():
            self.doctor_box.addItem(d.get_summary(), d.doctor_id)
        select_current_doctor(self.doctor_box)
        rows = self.maternity.active_pregnancies()
        fill_from_dicts(self.table, rows)
        for r, row in enumerate(rows):
            if row["risk_level"] == "High":
                for c in range(self.table.columnCount()):
                    self.table.item(r, c).setBackground(QColor("#fde0e0"))
                    self.table.item(r, c).setForeground(QColor("#000000"))
        self.update_preview()
        self.update_vitals_alert()

    def update_preview(self):
        try:
            pregnancy = Pregnancy(0, self.lmp_edit.date().toPyDate(), self.gravida.value())
        except ValueError as error:
            self.preview.setText(str(error))
            return
        self.preview.setText(
            f"Expected delivery: {pregnancy.expected_delivery_date():%d %b %Y}  |  "
            f"{pregnancy.get_summary()}  |  {pregnancy.days_to_due()} days to go")

    def update_vitals_alert(self):
        alerts = Pregnancy.vital_sign_alerts(self.systolic.value(), self.diastolic.value(),
                                             self.haemoglobin.value())
        self.vitals_alert.setText(
            "WARNING: " + "; ".join(alerts) + ". This pregnancy will be marked HIGH RISK."
            if alerts else "")

    def on_register(self):
        try:
            if self.mother_box.currentData() is None:
                raise ValueError("Register a female patient first (Patients tab).")
            pregnancy = Pregnancy(self.mother_box.currentData(),
                                  self.lmp_edit.date().toPyDate(), self.gravida.value())
            self.maternity.register_pregnancy(pregnancy)
            self.refresh()
            show_info(self, "Pregnancy registered. Expected delivery: "
                            f"{pregnancy.expected_delivery_date():%d %b %Y}.")
        except Exception as error:
            show_error(self, first_line(error))

    def on_visit(self):
        try:
            option = self.visit_box.currentData()
            if option is None:
                raise ValueError("There is no active pregnancy to record a visit for.")
            self.maternity.record_antenatal_visit(
                option["pregnancy_id"], self.visit_date.date().toPyDate(),
                self.weight.value(), self.systolic.value(), self.diastolic.value(),
                self.haemoglobin.value(), self.visit_notes.text())
            self.visit_notes.clear()
            self.refresh()
            show_info(self, "Antenatal visit saved.")
        except Exception as error:
            show_error(self, first_line(error))

    def on_deliver(self):
        try:
            option = self.delivery_box.currentData()
            if option is None:
                raise ValueError("There is no active pregnancy to record a delivery for.")
            birth_date = self.delivery_date.date().toPyDate()
            baby = Newborn(self.baby_name.text() or "Baby", option["last_name"],
                           self.baby_sex.currentText(), birth_date,
                           self.baby_weight.value(), self.apgar.value())
            delivered_at = datetime.combine(birth_date, datetime.now().time())
            baby_id = self.maternity.record_delivery(
                option["pregnancy_id"], self.doctor_box.currentData(), delivered_at,
                self.delivery_type.currentText(), self.complications.text(), baby,
                self.outcome.currentText())
            self.baby_name.clear()
            self.complications.clear()
            self.refresh()
            if baby_id:
                show_info(self, f"Delivery recorded. {baby.get_summary()}\n"
                                f"The baby is now patient #{baby_id} and the "
                                "immunisation schedule has started.")
            else:
                show_info(self, "Stillbirth recorded. No baby record or vaccine schedule "
                                "was created. Please offer the family support.")
        except Exception as error:
            show_error(self, first_line(error))
