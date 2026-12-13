from PyQt6.QtWidgets import QAbstractItemView, QTableWidget, QTableWidgetItem

from sql_viewer.models import QueryResult, TableData


class ResultsTable(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.verticalHeader().setVisible(False)

    def show_result(self, result: QueryResult) -> None:
        self.clear()
        self.setColumnCount(len(result.columns))
        self.setHorizontalHeaderLabels(result.columns)
        self.setRowCount(len(result.rows))
        for i, row in enumerate(result.rows):
            for j, value in enumerate(row):
                self.setItem(i, j, QTableWidgetItem("" if value is None else str(value)))
        self.resizeColumnsToContents()

    def to_table_data(self, query: str) -> TableData:
        headers = [self.horizontalHeaderItem(c).text() for c in range(self.columnCount())]
        rows = [
            [(self.item(r, c).text() if self.item(r, c) else "") for c in range(self.columnCount())]
            for r in range(self.rowCount())
        ]
        return TableData(headers=headers, rows=rows, query=query)
