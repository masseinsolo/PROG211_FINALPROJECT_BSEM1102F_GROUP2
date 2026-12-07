import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from database.db_connection import Database
from gui.app_flow import run_app
from gui.theme import apply_theme


def main():
    app = QApplication(sys.argv)
    apply_theme(app)
    db = Database()
    try:
        db.connect()
    except Exception as error:
        QMessageBox.critical(None, "Database error",
                             f"Could not connect to PostgreSQL:\n{error}")
        return 1
    code = run_app(db)
    db.close()
    return code


if __name__ == "__main__":
    sys.exit(main())
