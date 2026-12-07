from datetime import date

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow,
                             QMessageBox, QPushButton, QTabWidget, QVBoxLayout, QWidget)

from gui.appointments_tab import AppointmentsTab
from gui.dashboard_tab import DashboardTab
from gui.immunisation_tab import ImmunisationTab
from gui.maternity_tab import MaternityTab
from gui.patients_tab import PatientsTab
from gui.records_tab import RecordsTab
from gui.profile_dialogs import AvatarButton, ChangePasswordDialog, ProfileDialog, build_profile_menu
from gui.reports_tab import ReportsTab


ABOUT_TEXT = (
    "SaloneCare\n"
    "Every patient. Every record. Safely.\n\n"
    "A clinic record system for Sierra Leone that keeps patient records, "
    "appointments, consultations, medicine stock, maternity care and child "
    "immunisation in one place.\n\n"
    "Allergy Guard: SaloneCare warns the doctor on screen, and the database "
    "refuses the prescription, whenever a medicine conflicts with a patient's "
    "recorded allergy.\n\n"
    "Mother and Baby Link: every live birth becomes a patient record linked to "
    "the mother, with the child's vaccine schedule started automatically. "
    "High-risk pregnancies are flagged from age, blood pressure and anaemia.\n\n"
    "Built with Python OOP, PyQt6 and PostgreSQL. Open source (MIT)."
)


class MainWindow(QMainWindow):
    """Top-level window that hosts one tab per feature."""

    def __init__(self, patient_service, clinic_service, maternity_service, auth_service):
        super().__init__()
        self.auth = auth_service
        self.logged_out = False
        self.auto_logout = False
        self.setWindowTitle("SaloneCare - Clinic Record System")
        self.resize(1100, 650)
        self.tabs = QTabWidget()
        self.tabs.addTab(DashboardTab(clinic_service), "Dashboard")
        self.tabs.addTab(PatientsTab(patient_service), "Patients")
        self.tabs.addTab(AppointmentsTab(patient_service, clinic_service), "Appointments")
        self.tabs.addTab(RecordsTab(patient_service, clinic_service), "Medical Records")
        self.tabs.addTab(MaternityTab(clinic_service, maternity_service), "Maternity")
        self.tabs.addTab(ImmunisationTab(maternity_service), "Immunisation")
        self.tabs.addTab(ReportsTab(clinic_service), "Reports")
        for index in range(self.tabs.count()):
            page = self.tabs.widget(index)
            page.setObjectName("page")
            page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.tabs.tabBar().hide()
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.setCentralWidget(self._build_shell())
        self.statusBar().showMessage("SaloneCare | Allergy Guard ON | Mother and Baby Link | PostgreSQL | Open-source (MIT) | DPG-aligned")
        help_menu = self.menuBar().addMenu("Help")
        help_menu.addAction("About SaloneCare").triggered.connect(self.show_about)

    def _build_shell(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 22, 16, 14)
        side.setSpacing(4)
        logo = QLabel("SaloneCare")
        logo.setObjectName("logo")
        tagline = QLabel("Every patient. Every record. Safely.")
        tagline.setObjectName("sidetag")
        tagline.setWordWrap(True)
        side.addWidget(logo)
        side.addWidget(tagline)
        side.addSpacing(20)
        group = QButtonGroup(self)
        self.nav_buttons = []
        for index in range(self.tabs.count()):
            button = QPushButton(self.tabs.tabText(index))
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked, i=index: self.tabs.setCurrentIndex(i))
            group.addButton(button)
            side.addWidget(button)
            self.nav_buttons.append(button)
        side.addStretch()
        footer = QLabel("Allergy Guard is ON")
        footer.setObjectName("sidefoot")
        side.addWidget(footer)

        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(66)
        head = QHBoxLayout(header)
        head.setContentsMargins(26, 0, 26, 0)
        self.page_title = QLabel()
        self.page_title.setObjectName("pagetitle")
        today = QLabel(date.today().strftime("%A, %d %B %Y"))
        today.setObjectName("today")
        pill = QLabel("Allergy Guard ON")
        pill.setObjectName("pill")
        head.addWidget(self.page_title)
        head.addStretch()
        head.addWidget(today)
        head.addSpacing(14)
        head.addWidget(pill, 0, Qt.AlignmentFlag.AlignVCenter)
        head.addSpacing(14)
        self.avatar = AvatarButton(self.open_profile_menu)
        head.addWidget(self.avatar, 0, Qt.AlignmentFlag.AlignVCenter)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.addWidget(self.tabs)
        main = QVBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        main.addWidget(header)
        main.addWidget(content, 1)
        main_area = QWidget()
        main_area.setLayout(main)

        root = QWidget()
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(sidebar)
        row.addWidget(main_area, 1)
        self.update_navigation(0)
        return root

    def update_navigation(self, index):
        self.page_title.setText(self.tabs.tabText(index))
        self.nav_buttons[index].setChecked(True)

    def on_tab_changed(self, index):
        self.update_navigation(index)
        self.tabs.widget(index).refresh()

    def show_about(self):
        QMessageBox.about(self, "About SaloneCare", ABOUT_TEXT)

    def open_profile_menu(self):
        menu = build_profile_menu(self, lambda: ProfileDialog(self.auth, self).exec(),
                                  lambda: ChangePasswordDialog(self.auth, self).exec(),
                                  self.sign_out)
        corner = self.avatar.mapToGlobal(self.avatar.rect().bottomRight())
        corner.setX(corner.x() - menu.sizeHint().width())
        menu.exec(corner)

    def sign_out(self, automatic=False):
        if not automatic:
            if QMessageBox.question(self, "Sign out", "Sign out of SaloneCare?") \
                    != QMessageBox.StandardButton.Yes:
                return
        self.logged_out = True
        self.auto_logout = automatic
        self.close()
