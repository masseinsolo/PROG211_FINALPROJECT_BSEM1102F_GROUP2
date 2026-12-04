from PyQt6.QtWidgets import (QAbstractItemView, QHeaderView, QMessageBox,
                             QTableWidget, QTableWidgetItem)


def make_table(headers=()):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(list(headers))
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setAlternatingRowColors(True)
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


def show_error(parent, message):
    QMessageBox.critical(parent, "Error", str(message))


def show_info(parent, message):
    QMessageBox.information(parent, "Success", message)


def confirm(parent, message):
    answer = QMessageBox.question(parent, "Confirm", message)
    return answer == QMessageBox.StandardButton.Yes
