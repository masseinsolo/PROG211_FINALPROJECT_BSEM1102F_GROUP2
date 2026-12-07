from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from gui.helpers import fill_from_dicts, make_table, show_error, show_info


class ImmunisationTab(QWidget):
    """Child immunisation schedule: what is overdue, due soon and upcoming."""

    FILTERS = ("All", "Overdue", "Due soon", "Upcoming")

    def __init__(self, maternity_service):
        super().__init__()
        self.maternity = maternity_service
        self.filter_box = QComboBox()
        self.filter_box.addItems(ImmunisationTab.FILTERS)
        self.filter_box.currentIndexChanged.connect(self.refresh)
        self.summary = QLabel()
        given = QPushButton("Mark selected vaccine as given today")
        given.clicked.connect(self.on_given)
        top = QHBoxLayout()
        top.addWidget(self.filter_box)
        top.addWidget(self.summary, 1)
        top.addWidget(given)
        self.table = make_table()
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.table)
        self.refresh()

    def refresh(self):
        rows = self.maternity.vaccines_due()
        overdue = sum(1 for r in rows if r["status"] == "Overdue")
        self.summary.setText(f"{len(rows)} vaccines still to give, {overdue} overdue")
        wanted = self.filter_box.currentText()
        rows = [r for r in rows if wanted == "All" or r["status"] == wanted]
        fill_from_dicts(self.table, rows)
        for r, row in enumerate(rows):
            if row["status"] == "Overdue":
                for c in range(self.table.columnCount()):
                    self.table.item(r, c).setBackground(QColor("#fde0e0"))
                    self.table.item(r, c).setForeground(QColor("#000000"))

    def on_given(self):
        row = self.table.currentRow()
        if row < 0:
            return show_error(self, "Select a vaccine in the table first.")
        try:
            self.maternity.mark_vaccine_given(int(self.table.item(row, 0).text()))
            self.refresh()
            show_info(self, "Vaccine recorded as given.")
        except Exception as error:
            show_error(self, str(error).strip().split("\n")[0])
