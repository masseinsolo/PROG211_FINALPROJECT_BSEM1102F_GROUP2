from PyQt6.QtWidgets import QMainWindow, QTabWidget

from gui.appointments_tab import AppointmentsTab
from gui.patients_tab import PatientsTab
from gui.records_tab import RecordsTab
from gui.reports_tab import ReportsTab


class MainWindow(QMainWindow):
    """Top-level window that hosts one tab per feature."""

    def __init__(self, patient_service, clinic_service):
        super().__init__()
        self.setWindowTitle("Patient Record System")
        self.resize(1100, 650)
        self.tabs = QTabWidget()
        self.tabs.addTab(PatientsTab(patient_service), "Patients")
        self.tabs.addTab(AppointmentsTab(patient_service, clinic_service), "Appointments")
        self.tabs.addTab(RecordsTab(patient_service, clinic_service), "Medical Records")
        self.tabs.addTab(ReportsTab(clinic_service), "Reports")
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.setCentralWidget(self.tabs)
        self.statusBar().showMessage("Connected to PostgreSQL | Open-source (MIT) | DPG-aligned")

    def on_tab_changed(self, index):
        self.tabs.widget(index).refresh()
