from models.session import Session
from PyQt6.QtWidgets import QComboBox, QVBoxLayout, QWidget

from gui.helpers import fill_from_dicts, make_table, show_error
from services.clinic_service import ClinicService


class ReportsTab(QWidget):
    """Shows the database views as read-only reports."""

    def __init__(self, clinic_service):
        super().__init__()
        self.clinic = clinic_service
        self.report_box = QComboBox()
        self.report_box.addItems([k for k in ClinicService.REPORTS
                                  if Session.is_admin() or not k.endswith('(admin)')])
        self.report_box.currentIndexChanged.connect(self.refresh)
        self.table = make_table()
        layout = QVBoxLayout(self)
        layout.addWidget(self.report_box)
        layout.addWidget(self.table)
        self.refresh()

    def refresh(self):
        try:
            fill_from_dicts(self.table, self.clinic.report(self.report_box.currentText()))
        except Exception as error:
            show_error(self, error)
