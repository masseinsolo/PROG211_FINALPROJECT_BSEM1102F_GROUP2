import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from database.db_connection import Database
from gui.main_window import MainWindow
from services.clinic_service import ClinicService
from services.patient_service import PatientService


def main():
    app = QApplication(sys.argv)
    db = Database()
    try:
        db.connect()
    except Exception as error:
        QMessageBox.critical(None, "Database error",
                             f"Could not connect to PostgreSQL:\n{error}")
        return 1
    window = MainWindow(PatientService(db), ClinicService(db))
    window.show()
    code = app.exec()
    db.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
