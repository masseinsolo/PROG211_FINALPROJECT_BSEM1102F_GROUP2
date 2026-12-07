from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QHeaderView, QMessageBox, QStyle,
                             QStyledItemDelegate, QStyleOptionViewItem, QTableWidget,
                             QTableWidgetItem)

PILL_COLUMNS = ("status", "risk_level", "outcome")
PILLS = {
    "Scheduled": ("#1D4ED8", "#DBEAFE"), "Upcoming": ("#475569", "#E2E8F0"),
    "Completed": ("#166534", "#DCFCE7"), "Normal": ("#166534", "#DCFCE7"),
    "Live birth": ("#166534", "#DCFCE7"), "Due soon": ("#92400E", "#FEF3C7"),
    "No-Show": ("#92400E", "#FEF3C7"), "Cancelled": ("#991B1B", "#FEE2E2"),
    "Overdue": ("#991B1B", "#FEE2E2"), "High": ("#991B1B", "#FEE2E2"),
    "Stillbirth": ("#991B1B", "#FEE2E2"),
}


class StatusDelegate(QStyledItemDelegate):
    """Draws status words (Overdue, High, Completed...) as coloured pills."""

    def paint(self, painter, option, index):
        text = str(index.data() or "")
        colors = PILLS.get(text)
        if colors is None:
            return super().paint(painter, option, index)
        plain = QStyleOptionViewItem(option)
        self.initStyleOption(plain, index)
        plain.text = ""
        widget = option.widget
        style = widget.style() if widget else QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, plain, painter, widget)
        width = painter.fontMetrics().horizontalAdvance(text) + 24
        rect = QRectF(option.rect.left() + 6, option.rect.center().y() - 11, width, 22)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors[1]))
        painter.drawRoundedRect(rect, 11, 11)
        painter.setPen(QColor(colors[0]))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
        painter.restore()


def make_table(headers=()):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(list(headers))
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setAlternatingRowColors(True)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(38)
    table.setShowGrid(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    return table


def fill_table(table, rows):
    table.setRowCount(0)
    for r, row in enumerate(rows):
        table.insertRow(r)
        for c, value in enumerate(row):
            table.setItem(r, c, QTableWidgetItem("" if value is None else str(value)))


def fill_from_dicts(table, rows):
    headers = list(rows[0].keys()) if rows else []
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    fill_table(table, [list(r.values()) for r in rows])
    if not hasattr(table, "pill_delegate"):
        table.pill_delegate = StatusDelegate(table)
    for c, header in enumerate(headers):
        table.setItemDelegateForColumn(c, table.pill_delegate if header in PILL_COLUMNS else None)


def show_error(parent, message):
    QMessageBox.critical(parent, "Error", str(message))


def show_info(parent, message):
    QMessageBox.information(parent, "Success", message)


def confirm(parent, message):
    answer = QMessageBox.question(parent, "Confirm", message)
    return answer == QMessageBox.StandardButton.Yes


def select_current_doctor(box):
    """Pre-select the signed-in doctor in a doctor drop-down."""
    from models.session import Session
    index = box.findData(Session.doctor_id())
    if index >= 0:
        box.setCurrentIndex(index)
