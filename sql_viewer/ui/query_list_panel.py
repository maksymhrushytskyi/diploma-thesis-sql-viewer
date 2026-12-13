"""Sidebar box with a list of queries and a trash button (history, favorites)."""

from typing import Any, Iterable, Optional, Tuple

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QGroupBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout,
)

QUERY_ROLE = Qt.ItemDataRole.UserRole
ID_ROLE = int(Qt.ItemDataRole.UserRole) + 1


class QueryListPanel(QGroupBox):
    query_activated = pyqtSignal(str)
    trash_clicked = pyqtSignal()

    def __init__(self, title: str, label: str, trash_tooltip: str, parent=None):
        super().__init__(title, parent)
        layout = QVBoxLayout(self)

        header = QHBoxLayout()
        header.addWidget(QLabel(label))
        trash = QPushButton("🗑️")
        trash.setToolTip(trash_tooltip)
        trash.clicked.connect(lambda: self.trash_clicked.emit())
        header.addWidget(trash)
        layout.addLayout(header)

        self.list = QListWidget()
        self.list.itemClicked.connect(
            lambda item: self.query_activated.emit(item.data(QUERY_ROLE))
        )
        layout.addWidget(self.list)

    def set_items(self, items: Iterable[Tuple[str, str, Any]]) -> None:
        """Fill the list with ``(display_text, full_query, item_id)`` tuples."""
        self.list.clear()
        for display, query, item_id in items:
            item = QListWidgetItem(display)
            item.setToolTip(query)
            item.setData(QUERY_ROLE, query)
            item.setData(ID_ROLE, item_id)
            self.list.addItem(item)

    def selected(self) -> Optional[Tuple[str, Any]]:
        """Return ``(display_text, item_id)`` of the selected item, if any."""
        item = self.list.currentItem()
        return (item.text(), item.data(ID_ROLE)) if item else None
