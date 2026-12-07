from models.session import Session
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QGridLayout, QLabel, QVBoxLayout, QWidget


class DashboardTab(QWidget):
    """Home screen: live numbers that show what needs attention today."""

    CARDS = (("patients", "Active patients", False),
             ("appointments_today", "Appointments today", False),
             ("active_pregnancies", "Active pregnancies", False),
             ("high_risk_pregnancies", "High-risk pregnancies", True),
             ("births_this_year", "Births this year", False),
             ("overdue_vaccines", "Overdue vaccines", True),
             ("low_stock_medicines", "Low-stock medicines", True))

    def __init__(self, clinic_service):
        super().__init__()
        self.clinic = clinic_service
        self.values = {}
        self.cards = {}
        title = QLabel(f"Welcome, {Session.display_name()}" if Session.user else "Welcome to SaloneCare")
        title.setStyleSheet("font-size: 26px; font-weight: 800; color: #1F2933;")
        tagline = QLabel("Every patient. Every record. Safely.")
        tagline.setStyleSheet("color: #52606D; font-size: 14px;")
        grid = QGridLayout()
        grid.setSpacing(16)
        for index, (key, caption, alert) in enumerate(DashboardTab.CARDS):
            card = QFrame()
            card.setMinimumHeight(120)
            box = QVBoxLayout(card)
            value = QLabel("0")
            value.setAlignment(Qt.AlignmentFlag.AlignCenter)
            text = QLabel(caption)
            text.setAlignment(Qt.AlignmentFlag.AlignCenter)
            text.setStyleSheet("border: none; background: transparent; color: rgba(255,255,255,0.9); font-size: 14px; font-weight: 600;")
            box.addWidget(value)
            box.addWidget(text)
            grid.addWidget(card, index // 4, index % 4)
            self.values[key] = (value, alert)
            self.cards[key] = card
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(6)
        layout.addWidget(title)
        layout.addWidget(tagline)
        layout.addLayout(grid)
        layout.addStretch()
        self.refresh()

    def refresh(self):
        data = self.clinic.dashboard()
        for key, (label, alert) in self.values.items():
            number = data[key]
            colors = ("#F87171", "#DC2626") if alert and number > 0 else ("#14B8A6", "#0F766E")
            self.cards[key].setStyleSheet(
                "QFrame { border: none; border-radius: 16px; background: qlineargradient("
                f"x1:0, y1:0, x2:1, y2:1, stop:0 {colors[0]}, stop:1 {colors[1]}); }}")
            label.setText(str(number))
            label.setStyleSheet("border: none; background: transparent; font-size: 38px; font-weight: 800; color: white;")
