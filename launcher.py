"""Double-click entry point of the packaged Patient Record System app."""
import os
import subprocess
import sys
import time

from PyQt6.QtWidgets import QApplication, QInputDialog, QLineEdit, QMessageBox

from database import bootstrap
from database.db_connection import Database
from gui.main_window import MainWindow
from services.clinic_service import ClinicService
from services.patient_service import PatientService

POSTGRES_APP = "/Applications/Postgres.app"

NOT_RUNNING = (
    "PostgreSQL is not running (or not installed).\n\n"
    "1. Download Postgres.app from postgresapp.com and move it to Applications.\n"
    "2. Open it and click Initialize.\n"
    "3. Open Patient Record System again."
)


def wait_for_server():
    """On a Mac with Postgres.app installed, open it and wait for the server."""
    if sys.platform != "darwin" or not os.path.exists(POSTGRES_APP):
        return False
    subprocess.run(["open", "-a", "Postgres"])
    for _ in range(30):
        time.sleep(1)
        if bootstrap.server_is_up():
            return True
    return False


def get_login():
    if not bootstrap.server_is_up() and not wait_for_server():
        QMessageBox.critical(None, "PostgreSQL is not running", NOT_RUNNING)
        return None
    login = bootstrap.auto_login()
    for _ in range(3):
        if login:
            return login
        password, ok = QInputDialog.getText(
            None, "PostgreSQL password",
            "Enter your PostgreSQL password\n(leave empty if you have none):",
            QLineEdit.EchoMode.Password)
        if not ok:
            return None
        login = bootstrap.login_with_password(password)
        if not login:
            QMessageBox.warning(None, "Wrong password", "That password did not work.")
    return login


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Patient Record System")
    login = get_login()
    if login is None:
        return 1
    user, password, admin_db = login
    try:
        bootstrap.ensure_database(user, password, admin_db)
        bootstrap.ensure_schema(user, password)
        bootstrap.apply_environment(user, password)
        db = Database()
        db.connect()
    except Exception as error:
        QMessageBox.critical(None, "Database error", str(error))
        return 1
    window = MainWindow(PatientService(db), ClinicService(db))
    window.show()
    code = app.exec()
    db.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
