from PyQt6.QtCore import QEvent, QObject, QTimer
from PyQt6.QtWidgets import QApplication, QDialog

from gui.auth_dialog import AuthDialog
from gui.main_window import MainWindow
from models.session import Session
from services.auth_service import AuthService
from services.clinic_service import ClinicService
from services.maternity_service import MaternityService
from services.patient_service import PatientService


class IdleWatcher(QObject):
    """Signs the doctor out after a period with no mouse or keyboard use."""

    ACTIVITY = (QEvent.Type.MouseButtonPress, QEvent.Type.KeyPress, QEvent.Type.MouseMove)

    def __init__(self, minutes, on_idle):
        super().__init__()
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(minutes * 60 * 1000)
        self.timer.timeout.connect(on_idle)
        self.timer.start()

    def eventFilter(self, _obj, event):
        if event.type() in self.ACTIVITY:
            self.timer.start()
        return False

    def stop(self):
        self.timer.stop()


def run_app(db):
    """Sign in -> main window -> (sign out -> sign in again) until the app is closed."""
    app = QApplication.instance()
    auth = AuthService(db)
    notice = ""
    while True:
        dialog = AuthDialog(auth, notice)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return 0
        Session.start(dialog.user)
        window = MainWindow(PatientService(db), ClinicService(db), MaternityService(db), auth)
        watcher = IdleWatcher(15, lambda: window.sign_out(automatic=True))
        app.installEventFilter(watcher)
        window.show()
        app.exec()
        app.removeEventFilter(watcher)
        watcher.stop()
        auth.log_event(Session.user["username"],
                       "Auto sign-out" if window.auto_logout else "Logout")
        Session.clear()
        if not window.logged_out:
            return 0
        notice = "You were signed out after 15 minutes of inactivity." if window.auto_logout else ""
