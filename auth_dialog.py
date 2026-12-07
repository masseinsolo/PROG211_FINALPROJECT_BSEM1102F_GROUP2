from datetime import date

from PyQt6.QtCore import QDate, QSettings, Qt
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDateEdit, QDialog, QFormLayout, QFrame,
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
                             QStackedWidget, QVBoxLayout, QWidget)

from models.account import StaffAccount
from services.auth_service import AuthError


def _password_box():
    box = QLineEdit()
    box.setEchoMode(QLineEdit.EchoMode.Password)
    return box


def _eye(box):
    check = QCheckBox("Show password")
    check.toggled.connect(lambda on: box.setEchoMode(
        QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
    return check


class AuthDialog(QDialog):
    """Sign in / Create account. `self.user` holds the signed-in doctor on accept."""

    def __init__(self, auth_service, notice=""):
        super().__init__()
        self.auth = auth_service
        self.user = None
        self.settings = QSettings("SaloneCare", "SaloneCare")
        self.setWindowTitle("SaloneCare - Doctor sign in")
        self.setMinimumWidth(480)
        self.pages = QStackedWidget()
        self.pages.addWidget(self._login_page())
        self.pages.addWidget(self._register_page())
        brand = QLabel("SaloneCare")
        brand.setStyleSheet("font-size: 28px; font-weight: 800; color: #0B4F4A;")
        tag = QLabel("Every patient. Every record. Safely.")
        tag.setObjectName("muted")
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.addWidget(brand)
        root.addWidget(tag)
        root.addSpacing(10)
        root.addWidget(self.pages)
        self.first_run = self.auth.is_first_run()
        if notice:
            self.login_message.setText(notice)
        if self.first_run:
            self.show_register()

    # ---------- sign in ----------
    def _login_page(self):
        page = QWidget()
        self.login_user = QLineEdit()
        self.login_user.setPlaceholderText("Username or email")
        self.login_user.setText(self.settings.value("last_username", "") or "")
        self.login_pass = _password_box()
        self.login_pass.setPlaceholderText("Password")
        self.login_pass.returnPressed.connect(self.do_login)
        self.remember = QCheckBox("Remember my username on this computer")
        self.remember.setChecked(bool(self.settings.value("last_username", "")))
        self.login_message = QLabel("")
        self.login_message.setObjectName("error")
        self.login_message.setWordWrap(True)
        button = QPushButton("Sign in")
        button.clicked.connect(self.do_login)
        link = QPushButton("New doctor? Create an account")
        link.setObjectName("link")
        link.setCursor(Qt.CursorShape.PointingHandCursor)
        link.clicked.connect(self.show_register)
        title = QLabel("Welcome back, Doctor")
        title.setStyleSheet("font-size: 20px; font-weight: 700;")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        for widget in (title, self.login_user, self.login_pass, _eye(self.login_pass),
                       self.remember, self.login_message, button, link):
            layout.addWidget(widget)
        return page

    def do_login(self):
        try:
            user = self.auth.login(self.login_user.text(), self.login_pass.text())
        except AuthError as error:
            self.login_message.setText(str(error))
            self.login_pass.clear()
            return
        if self.remember.isChecked():
            self.settings.setValue("last_username", user["username"])
        else:
            self.settings.remove("last_username")
        self.user = user
        self.accept()

    # ---------- register ----------
    def _register_page(self):
        self.reg = {}
        for key in ("first", "last", "national_id", "license", "qualification", "specialization",
                    "phone", "email", "username"):
            self.reg[key] = QLineEdit()
        self.reg["gender"] = QComboBox()
        self.reg["gender"].addItems(StaffAccount.GENDERS)
        self.reg["dob"] = QDateEdit(QDate(1985, 1, 1))
        self.reg["dob"].setCalendarPopup(True)
        self.reg["dob"].setDisplayFormat("dd MMM yyyy")
        self.reg["department"] = QComboBox()
        self.reg["department"].addItem("(none)", None)
        for d in self.auth.departments():
            self.reg["department"].addItem(d["name"], d["department_id"])
        self.reg["qualification"].setPlaceholderText("e.g. MBChB")
        self.reg["license"].setPlaceholderText("Medical council licence no.")
        self.reg["phone"].setPlaceholderText("+232 76 000000")
        self.password = _password_box()
        self.password2 = _password_box()
        self.strength = QLabel("")
        self.password.textChanged.connect(lambda t: self.strength.setText(
            f"Strength: {StaffAccount.password_strength(t)}" if t else ""))
        suggest = QPushButton("Suggest a strong password")
        suggest.setObjectName("link")
        suggest.clicked.connect(self.suggest_password)
        self.access = _password_box()
        self.access_note = QLabel("")
        self.access_note.setObjectName("muted")
        self.access_note.setWordWrap(True)
        self.reg_message = QLabel("")
        self.reg_message.setObjectName("error")
        self.reg_message.setWordWrap(True)

        form = QFormLayout()
        form.addRow("First name", self.reg["first"])
        form.addRow("Last name", self.reg["last"])
        form.addRow("Gender", self.reg["gender"])
        form.addRow("Date of birth", self.reg["dob"])
        form.addRow("National ID", self.reg["national_id"])
        form.addRow("Licence number", self.reg["license"])
        form.addRow("Qualification", self.reg["qualification"])
        form.addRow("Specialization", self.reg["specialization"])
        form.addRow("Department", self.reg["department"])
        form.addRow("Phone", self.reg["phone"])
        form.addRow("Email", self.reg["email"])
        form.addRow("Username", self.reg["username"])
        form.addRow("Password", self.password)
        form.addRow("", self.strength)
        form.addRow("", suggest)
        form.addRow("Repeat password", self.password2)
        form.addRow("Hospital access code", self.access)
        form.addRow("", self.access_note)
        inner = QWidget()
        inner_layout = QVBoxLayout(inner)
        inner_layout.addLayout(form)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setMinimumHeight(380)
        scroll.setWidget(inner)

        create = QPushButton("Create account")
        create.clicked.connect(self.do_register)
        back = QPushButton("Already registered? Sign in")
        back.setObjectName("link")
        back.setCursor(Qt.CursorShape.PointingHandCursor)
        back.clicked.connect(self.show_login)
        self.reg_title = QLabel("Create your doctor account")
        self.reg_title.setStyleSheet("font-size: 20px; font-weight: 700;")
        self.reg_title.setWordWrap(True)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        for widget in (self.reg_title, scroll, self.reg_message, create, back):
            layout.addWidget(widget)
        return page

    def show_register(self):
        if self.first_run:
            self.reg_title.setText("First-time setup: create the admin account")
            self.access_note.setText("You are the first user. Choose a hospital access code "
                                     "(6+ characters). Other doctors will need it to register.")
        else:
            self.reg_title.setText("Create your doctor account")
            self.access_note.setText("Ask your hospital administrator for the access code.")
        self.pages.setCurrentIndex(1)

    def show_login(self):
        self.pages.setCurrentIndex(0)

    def suggest_password(self):
        generated = StaffAccount.generate_password()
        self.password.setText(generated)
        self.password2.setText(generated)
        self.password.setEchoMode(QLineEdit.EchoMode.Normal)
        self.password2.setEchoMode(QLineEdit.EchoMode.Normal)
        self.reg_message.setText("Write this password down somewhere safe before you continue.")

    def do_register(self):
        r = self.reg
        try:
            if self.password.text() != self.password2.text():
                raise AuthError("The two passwords do not match.")
            qdate = r["dob"].date()
            account = StaffAccount(
                r["first"].text().strip(), r["last"].text().strip(), r["username"].text(),
                r["email"].text(), r["phone"].text().strip(), r["gender"].currentText(),
                date(qdate.year(), qdate.month(), qdate.day()), r["national_id"].text(),
                r["license"].text(), r["qualification"].text(), r["specialization"].text(),
                r["department"].currentData())
            self.auth.register(account, self.password.text(), self.access.text())
        except (ValueError, AuthError) as error:
            self.reg_message.setText(str(error))
            return
        self.login_user.setText(account.username)
        self.login_pass.clear()
        self.login_message.setStyleSheet("color: #166534;")
        self.login_message.setText("Account created. Please sign in.")
        for box in (self.password, self.password2, self.access):
            box.clear()
        self.reg_message.clear()
        self.show_login()
