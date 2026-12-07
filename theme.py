from PyQt6.QtGui import QColor, QPalette

STYLE = """
* { font-family: "Segoe UI", "SF Pro Text", "Helvetica Neue", Arial, sans-serif; font-size: 13px; }
QWidget { background: transparent; color: #1F2933; }
QMainWindow, QDialog, QMessageBox { background: #EEF3F6; }
QLabel { background: transparent; }

QFrame#sidebar { background: #0F1A21; }
QLabel#logo { color: white; font-size: 20px; font-weight: 800; }
QLabel#sidetag { color: #7B8B96; font-size: 11px; }
QLabel#sidefoot { color: #5EEAD4; font-size: 11px; font-weight: 600; padding: 8px 4px; }
QPushButton#nav { background: transparent; color: #9FB0BB; text-align: left; border: none;
                  border-radius: 10px; padding: 12px 16px; font-weight: 600; }
QPushButton#nav:hover { background: #17262F; color: white; }
QPushButton#nav:checked { background: #173A40; color: #5EEAD4; }

QFrame#header { background: white; border-bottom: 1px solid #E1E7EB; }
QLabel#pagetitle { font-size: 20px; font-weight: 700; color: #1F2933; }
QLabel#today { color: #52606D; font-weight: 500; }
QLabel#pill { background: #CCFBF1; color: #0F766E; border-radius: 11px; padding: 3px 12px; font-weight: 700; font-size: 12px; }

QWidget#page { background: white; border-radius: 16px; }
QTabWidget::pane { border: none; background: transparent; }

QLineEdit, QComboBox, QDateEdit, QTimeEdit, QSpinBox, QDoubleSpinBox {
    background: white; border: 1px solid #CBD2D9; border-radius: 9px;
    padding: 6px 10px; min-height: 22px; selection-background-color: #0F766E; selection-color: white; }
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTimeEdit:focus,
QSpinBox:focus, QDoubleSpinBox:focus { border: 1px solid #0F9AA7; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox QAbstractItemView { background: white; border: 1px solid #CBD2D9;
    selection-background-color: #CCEFEA; selection-color: #0B3B37; outline: 0; }

QPushButton { background: #0F9AA7; color: white; border: none; border-radius: 9px;
              padding: 9px 18px; font-weight: 600; }
QPushButton:hover { background: #0E8793; }
QPushButton:pressed { background: #0B6F79; }
QPushButton:disabled { background: #9AA5B1; }

QTableWidget { background: white; alternate-background-color: #F8FAFB; color: #1F2933;
               border: 1px solid #E4E7EB; border-radius: 12px; gridline-color: transparent;
               selection-background-color: #D5F3EF; selection-color: #0B3B37; }
QTableWidget::item { padding: 6px; border: none; }
QHeaderView::section { background: #F1F6F8; color: #52606D; padding: 10px 8px; border: none;
                       border-bottom: 1px solid #E1E7EB; font-weight: 700; }
QTableCornerButton::section { background: #F1F6F8; border: none; }

QTabBar::tab { background: transparent; color: #52606D; padding: 9px 16px; font-weight: 600;
               border-bottom: 3px solid transparent; }
QTabBar::tab:selected { color: #0F766E; border-bottom: 3px solid #0F9AA7; }

QScrollBar:vertical { background: transparent; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: #CBD2D9; border-radius: 5px; min-height: 30px; }
QScrollBar:horizontal { background: transparent; height: 12px; margin: 2px; }
QScrollBar::handle:horizontal { background: #CBD2D9; border-radius: 5px; min-width: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }

QLabel#error { color: #B91C1C; }
QLabel#muted { color: #52606D; }
QPushButton#link { background: transparent; color: #0F7C86; border: none; padding: 6px; text-align: left; }
QPushButton#link:hover { text-decoration: underline; }
QDialog { background: white; }

QMenuBar { background: white; border-bottom: 1px solid #E1E7EB; }
QMenuBar::item { padding: 6px 12px; background: transparent; }
QMenuBar::item:selected { background: #E6F2F1; border-radius: 6px; }
QMenu { background: white; border: 1px solid #CBD2D9; padding: 4px; }
QMenu::item { padding: 7px 22px; border-radius: 6px; }
QMenu::item:selected { background: #E6F2F1; color: #0B4F4A; }
QStatusBar { background: white; color: #52606D; border-top: 1px solid #E1E7EB; }

QCalendarWidget QWidget { background: white; color: #1F2933; }
QCalendarWidget QAbstractItemView:enabled { background: white; color: #1F2933;
    selection-background-color: #0F9AA7; selection-color: white; }
"""


def apply_theme(app):
    app.setStyle("Fusion")
    palette = QPalette()
    for role, color in ((QPalette.ColorRole.Window, "#EEF3F6"), (QPalette.ColorRole.WindowText, "#1F2933"),
                        (QPalette.ColorRole.Base, "#FFFFFF"), (QPalette.ColorRole.AlternateBase, "#F8FAFB"),
                        (QPalette.ColorRole.Text, "#1F2933"), (QPalette.ColorRole.Button, "#0F9AA7"),
                        (QPalette.ColorRole.ButtonText, "#FFFFFF"), (QPalette.ColorRole.Highlight, "#0F9AA7"),
                        (QPalette.ColorRole.HighlightedText, "#FFFFFF")):
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)
