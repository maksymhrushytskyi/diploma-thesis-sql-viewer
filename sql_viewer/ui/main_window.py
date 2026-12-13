"""Main application window: database picker, query bar, results and sidebar."""

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCursor
from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
    QMessageBox, QPushButton, QScrollArea, QSplitter, QVBoxLayout, QWidget,
)

from sql_viewer import config
from sql_viewer.ai.client import AIError
from sql_viewer.ai.filenames import suggest_filename
from sql_viewer.ai.sql_generator import SQLGenerator
from sql_viewer.db.sqlite_service import SQLiteDatabase
from sql_viewer.export import EXPORTERS
from sql_viewer.models import Preferences, User
from sql_viewer.security.permissions import PermissionChecker
from sql_viewer.storage.history import QueryHistory
from sql_viewer.storage.user_store import UserStore
from sql_viewer.ui.query_list_panel import QueryListPanel
from sql_viewer.ui.results_table import ResultsTable
from sql_viewer.utils import preview
from sql_viewer.voice.speech import VoiceInputError, recognize_speech

log = logging.getLogger(__name__)

TABLE_BUTTON_COLUMNS = 4
EXPORT_FORMATS = {
    # extension: (button text, tooltip, dialog title, file filter)
    "pdf": ("📄 Експорт у PDF", "Зберегти поточні результати у PDF файл",
            "Зберегти як PDF", "PDF Files (*.pdf)"),
    "docx": ("📝 Експорт у Word", "Зберегти поточні результати у DOCX файл",
             "Зберегти як Word", "Word Files (*.docx)"),
    "xlsx": ("📊 Експорт у Excel", "Зберегти поточні результати у XLSX файл",
             "Зберегти як Excel", "Excel Files (*.xlsx)"),
}
TEMPLATES = {
    "Додати": "INSERT INTO {table} (...) VALUES (...);",
    "Видалити": "DELETE FROM {table} WHERE id=...;",
    "Оновити": "UPDATE {table} SET column=value WHERE id=...;",
}


@contextmanager
def busy_cursor():
    QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
    QApplication.processEvents()
    try:
        yield
    finally:
        QApplication.restoreOverrideCursor()


class MainWindow(QWidget):
    def __init__(self, user: User, user_store: UserStore):
        super().__init__()
        self.user = user
        self.store = user_store
        self.permissions = PermissionChecker(user_store)
        self.sql_generator = SQLGenerator()
        self.history = QueryHistory(
            config.HISTORY_DIR / f"user_{user.user_id}.json", limit=config.HISTORY_LIMIT
        )

        self.prefs = user_store.get_preferences(user.user_id)
        db_path = self.prefs.last_db_path
        if not db_path or not Path(db_path).exists():
            db_path = str(config.DEFAULT_PROJECT_DB)
        self.database = SQLiteDatabase(db_path)
        self.current_table = None

        self.setWindowTitle(f"SQL Viewer — {user.username}")
        self.resize(1000, 700)
        self._build_ui()

        self._reload_tables()
        self._refresh_history()
        self._refresh_favorites()

    # --- layout -------------------------------------------------------------
    def _build_ui(self):
        # Created first: both the sidebar and the content area connect to it.
        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText("SQL або питання природною мовою")
        self.query_input.returnPressed.connect(self.execute_query)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._build_sidebar())
        splitter.addWidget(self._build_content())
        splitter.setSizes([200, 800])

        layout = QHBoxLayout(self)
        layout.addWidget(splitter)

    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 0)

        self.history_panel = QueryListPanel("Історія запитів", "Історія", "Очистити історію")
        self.history_panel.query_activated.connect(self.query_input.setText)
        self.history_panel.trash_clicked.connect(self.clear_history)
        layout.addWidget(self.history_panel)

        self.favorites_panel = QueryListPanel(
            "Закріплені запити", "Закріплені", "Видалити закріплений запит"
        )
        self.favorites_panel.query_activated.connect(self._run_favorite)
        self.favorites_panel.trash_clicked.connect(self.delete_favorite)
        layout.addWidget(self.favorites_panel)
        return sidebar

    def _build_content(self) -> QWidget:
        content = QWidget()
        layout = QVBoxLayout(content)

        # Database selection
        db_row = QHBoxLayout()
        db_row.addWidget(QLabel("База даних:"))
        self.db_path_label = QLabel(str(self.database.path))
        db_row.addWidget(self.db_path_label, 1)
        select_db = QPushButton("Вибрати БД")
        select_db.clicked.connect(self.select_database)
        db_row.addWidget(select_db)
        layout.addLayout(db_row)

        # Quick access to tables
        layout.addWidget(QLabel("Таблиці бази даних:"))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMaximumHeight(120)
        tables_container = QWidget()
        self.tables_grid = QGridLayout(tables_container)
        scroll.setWidget(tables_container)
        layout.addWidget(scroll)

        # Query input
        query_row = QHBoxLayout()
        query_row.addWidget(QLabel("Введіть ваш запит:"))
        query_row.addWidget(self.query_input)
        for text, tooltip, slot in (
            ("🎤", "Голосове введення", self.voice_input),
            ("📌", "Закріпити запит", self.add_to_favorites),
        ):
            button = QPushButton(text)
            button.setToolTip(tooltip)
            button.clicked.connect(slot)
            query_row.addWidget(button)
        layout.addLayout(query_row)

        # Main actions
        actions = QHBoxLayout()
        for text, slot in (("Генерувати ШІ", self.ai_query),
                           ("Виконати SQL запит", self.execute_query)):
            button = QPushButton(text)
            button.setMinimumHeight(40)
            button.clicked.connect(slot)
            actions.addWidget(button)
        layout.addLayout(actions)

        # SQL templates
        templates = QHBoxLayout()
        for text, template in TEMPLATES.items():
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, t=template: self._insert_template(t))
            templates.addWidget(button)
        layout.addLayout(templates)

        # Export
        exports = QHBoxLayout()
        for extension, (text, tooltip, _, _) in EXPORT_FORMATS.items():
            button = QPushButton(text)
            button.setToolTip(tooltip)
            button.clicked.connect(lambda _=False, ext=extension: self.export_results(ext))
            exports.addWidget(button)
        layout.addLayout(exports)

        self.results = ResultsTable()
        layout.addWidget(self.results)
        return content

    # --- database -------------------------------------------------------------
    def select_database(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Виберіть файл бази даних SQLite",
            str(self.database.path.parent), config.SQLITE_FILE_FILTER,
        )
        if not path:
            return
        self.database = SQLiteDatabase(path)
        self.db_path_label.setText(path)
        self.current_table = None
        if self._reload_tables():
            self._save_preferences(last_db_path=path)

    def _reload_tables(self) -> bool:
        while self.tables_grid.count():
            widget = self.tables_grid.takeAt(0).widget()
            if widget:
                widget.deleteLater()
        try:
            tables = self.database.list_tables()
        except sqlite3.Error as error:
            QMessageBox.warning(self, "База даних", f"Не вдалося відкрити базу даних:\n{error}")
            return False
        for index, name in enumerate(tables):
            button = QPushButton(name)
            button.clicked.connect(lambda _=False, table=name: self.show_table(table))
            self.tables_grid.addWidget(
                button, index // TABLE_BUTTON_COLUMNS, index % TABLE_BUTTON_COLUMNS
            )
        return True

    def show_table(self, table: str):
        self.current_table = table
        self.query_input.setText(self.database.select_all_query(table))
        self.execute_query()

    def execute_query(self):
        query = self.query_input.text().strip()
        if not query:
            return
        if not self.permissions.is_allowed(self.user, query):
            QMessageBox.warning(self, "Помилка прав доступу",
                                "У вас немає прав на виконання цього запиту")
            return

        if self.history.add(query):
            self._refresh_history()

        try:
            result = self.database.execute(query)
        except sqlite3.Error as error:
            log.warning("Query failed: %s", error)
            QMessageBox.warning(self, "Помилка запиту", str(error))
            return
        self.results.show_result(result)

    def _insert_template(self, template: str):
        self.query_input.setText(template.format(table=self.current_table or "your_table"))
        self.query_input.setFocus()

    # --- AI and voice -----------------------------------------------------------
    def ai_query(self):
        question = self.query_input.text().strip()
        with busy_cursor():
            ok, message = self.sql_generator.validate_request(question)
        if not ok:
            QMessageBox.warning(self, "Валідація запиту", message)
            return
        try:
            with busy_cursor():
                schema = self.database.get_schema()
                sql = self.sql_generator.generate(question, schema)
        except (AIError, sqlite3.Error) as error:
            QMessageBox.critical(self, "Помилка ШІ", f"Помилка при генерації запиту:\n{error}")
            return
        self.query_input.setText(sql)
        self.execute_query()

    def voice_input(self):
        self.query_input.setText("Говоріть...")
        try:
            with busy_cursor():
                text = recognize_speech()
        except VoiceInputError as error:
            self.query_input.clear()
            QMessageBox.information(self, "Голосове введення", str(error))
            return
        self.query_input.setText(text)

    # --- history and favorites --------------------------------------------------
    def _refresh_history(self):
        self.history.load()
        self.history_panel.set_items((preview(q), q, None) for q in self.history.items)

    def clear_history(self):
        if self._confirm("Ви впевнені, що хочете очистити всю історію?"):
            self.history.clear()
            self._refresh_history()

    def _refresh_favorites(self):
        favorites = self.store.list_favorites(self.user.user_id)
        self.favorites_panel.set_items(
            (f.display_name, f.query, f.favorite_id) for f in favorites
        )

    def _run_favorite(self, query: str):
        self.query_input.setText(query)
        self.execute_query()

    def add_to_favorites(self):
        query = self.query_input.text().strip()
        if not query:
            return
        if any(f.query == query for f in self.store.list_favorites(self.user.user_id)):
            QMessageBox.information(self, "Дублікат", "Цей запит вже закріплено")
            return
        name, ok = QInputDialog.getText(
            self, "Назва закладки", "Введіть назву для закріпленого запиту:"
        )
        if ok:
            self.store.add_favorite(self.user.user_id, query, name.strip())
            self._refresh_favorites()

    def delete_favorite(self):
        selected = self.favorites_panel.selected()
        if not selected:
            QMessageBox.warning(self, "Видалення закладки",
                                "Спочатку виберіть закладку для видалення")
            return
        name, favorite_id = selected
        if self._confirm(f'Ви впевнені, що хочете видалити закладку "{name}"?'):
            self.store.delete_favorite(self.user.user_id, favorite_id)
            self._refresh_favorites()

    # --- export -----------------------------------------------------------------
    def export_results(self, extension: str):
        if self.results.columnCount() == 0:
            QMessageBox.warning(self, "Експорт", "Немає даних для експорту!")
            return
        query = self.query_input.text().strip()
        _, _, title, file_filter = EXPORT_FORMATS[extension]

        export_dir = Path(self.prefs.export_dir or config.DEFAULT_EXPORT_DIR)
        if not export_dir.exists():
            export_dir = Path.home()
        with busy_cursor():
            suggested = export_dir / suggest_filename(query, extension)

        path, _ = QFileDialog.getSaveFileName(self, title, str(suggested), file_filter)
        if not path:
            return
        try:
            with busy_cursor():
                EXPORTERS[extension](path, self.results.to_table_data(query))
        except Exception as error:  # report any export failure to the user
            log.exception("Export failed")
            QMessageBox.critical(self, "Помилка експорту", f"Не вдалося створити файл.\n{error}")
            return
        self._save_preferences(export_dir=str(Path(path).parent))
        QMessageBox.information(self, "Експорт", f"Файл успішно збережено як:\n{path}")

    # --- helpers ----------------------------------------------------------------
    def _save_preferences(self, **changes):
        self.prefs = Preferences(
            last_db_path=changes.get("last_db_path", self.prefs.last_db_path),
            export_dir=changes.get("export_dir", self.prefs.export_dir),
        )
        self.store.save_preferences(self.user.user_id, self.prefs)

    def _confirm(self, question: str) -> bool:
        reply = QMessageBox.question(
            self, "Підтвердження", question,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return reply == QMessageBox.StandardButton.Yes
