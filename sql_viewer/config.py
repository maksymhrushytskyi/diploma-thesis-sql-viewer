"""Application-wide settings and file locations.

Everything the app writes at runtime (user database, query history) lives in
``DATA_DIR``. Set the ``SQL_VIEWER_DATA_DIR`` environment variable to move it.
"""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = Path(os.environ.get("SQL_VIEWER_DATA_DIR", PROJECT_ROOT / "data"))
USER_DB_PATH = DATA_DIR / "user_management.db"
DEFAULT_PROJECT_DB = DATA_DIR / "project_management.db"
HISTORY_DIR = DATA_DIR / "history"

DEFAULT_EXPORT_DIR = Path.home() / "Documents"

HISTORY_LIMIT = 50
LIST_PREVIEW_LENGTH = 50

# Created on first launch when the user database is empty.
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = os.environ.get("SQL_VIEWER_ADMIN_PASSWORD", "admin123")

AI_MODEL = os.environ.get("SQL_VIEWER_AI_MODEL", "gpt-4")
VOICE_LANGUAGE = "uk-UA"
VOICE_TIMEOUT_SECONDS = 5

SQLITE_FILE_FILTER = "SQLite Files (*.db *.sqlite *.db3);;All Files (*)"
