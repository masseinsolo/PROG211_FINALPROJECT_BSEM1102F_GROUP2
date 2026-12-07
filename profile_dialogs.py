from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath
from PyQt6.QtWidgets import (QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMenu,
                             QPushButton, QVBoxLayout, QWidget)

from gui.helpers import show_error, show_info
from models.account import StaffAccount
from models.session import Session
from services.auth_service import AuthError


class AvatarCircle(QWidget):
    """A round badge with the doctor's initials (used by the button and the profile)."""

    def __init__(self, size=42, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(1.5, 1.5, self.width() - 3, self.height() - 3)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor("#0F9AA7"))
        gradient.setColorAt(1, QColor("#0B4F4A"))
        path = QPainterPath()
        path.addEllipse(rect)
        painter.fillPath(path, gradient)
        painter.setPen(QColor("white"))
        font = QFont(self.font())
        font.setBold(True)
        font.setPixelSize(int(self.height() * 0.38))
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, Session.initials())


class AvatarButton(AvatarCircle):
    """Clickable circle at the top right; opens the profile menu."""

    def __init__(self, on_click, parent=None):
        super().__init__(44, parent)
        self._on_click = on_click
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Your account")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_click()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor("#B7E4E1"))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1))


def build_profile_menu(parent, on_profile, on_password, on_sign_out):
    menu = QMenu(parent)
    user = Session.user
    name = menu.addAction(Session.display_name())
    name.setEnabled(False)
    detail = menu.addAction(f"{user['specialization'] or 'Doctor'}  |  {user['role'].title()}")
    detail.setEnabled(False)
    menu.addSeparator()
    menu.addAction("My profile").triggered.connect(on_profile)
    menu.addAction("Change password").triggered.connect(on_password)
    menu.addSeparator()
    menu.addAction("Sign out").triggered.connect(on_sign_out)
    return menu


class ProfileDialog(QDialog):
    def __init__(self, auth_service, parent=None):
        super().__init__(parent)
        self.setWindowTitle("My profile")
        self.setMinimumWidth(420)
        info = auth_service.profile(Session.user["user_id"])
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(AvatarCircle(72))
        names = QVBoxLayout()
        title = QLabel(Session.display_name())
        title.setStyleSheet("font-size: 20px; font-weight: 800;")
        sub = QLabel(f"{info['specialization']} - {info['department'] or 'No department'}")
        sub.setObjectName("muted")
        names.addWidget(title)
        names.addWidget(sub)
        top.addLayout(names)
        top.addStretch()
        layout.addLayout(top)
        form = QFormLayout()
        last = info["last_login"].strftime("%d %b %Y, %H:%M") if info["last_login"] else "First sign-in"
        changed = info["password_changed_at"].strftime("%d %b %Y") if info["password_changed_at"] else "-"
        for label, value in (
                ("Username", info["username"]), ("Role", info["role"].title()),
                ("Email", info["email"]), ("Phone", info["phone"]),
                ("Licence number", info["license_number"] or "-"),
                ("Qualification", info["qualification"] or "-"),
                ("Gender", info["gender"] or "-"),
                ("Date of birth", str(info["date_of_birth"] or "-")),
                ("Last sign-in", last), ("Password changed", changed)):
            value_label = QLabel(str(value))
            value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            form.addRow(label, value_label)
        layout.addLayout(form)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        layout.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)


class ChangePasswordDialog(QDialog):
    def __init__(self, auth_service, parent=None):
        super().__init__(parent)
        self.auth = auth_service
        self.setWindowTitle("Change password")
        self.setMinimumWidth(380)
        self.old = QLineEdit()
        self.new = QLineEdit()
        self.again = QLineEdit()
        for box in (self.old, self.new, self.again):
            box.setEchoMode(QLineEdit.EchoMode.Password)
        self.strength = QLabel("")
        self.new.textChanged.connect(
            lambda text: self.strength.setText(
                f"Strength: {StaffAccount.password_strength(text)}" if text else ""))
        form = QFormLayout()
        form.addRow("Current password", self.old)
        form.addRow("New password", self.new)
        form.addRow("", self.strength)
        form.addRow("Repeat new password", self.again)
        save = QPushButton("Save new password")
        save.clicked.connect(self.save)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(save)

    def save(self):
        if self.new.text() != self.again.text():
            return show_error(self, "The two new passwords do not match.")
        try:
            self.auth.change_password(Session.user["user_id"], Session.user["username"],
                                      self.old.text(), self.new.text())
        except AuthError as error:
            return show_error(self, str(error))
        show_info(self, "Your password was changed.")
        self.accept()
