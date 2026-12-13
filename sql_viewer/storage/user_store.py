"""Users, preferences, favorites and permissions (``user_management.db``)."""

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List, Optional, Union

from sql_viewer.models import Favorite, Preferences, User
from sql_viewer.security.passwords import hash_password, is_hashed, verify_password

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role     TEXT DEFAULT 'user'
);
CREATE TABLE IF NOT EXISTS user_preferences (
    user_id         INTEGER PRIMARY KEY,
    last_db_path    TEXT,
    pdf_export_path TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
CREATE TABLE IF NOT EXISTS user_permissions (
    permission_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER,
    table_name    TEXT NOT NULL,
    can_select    BOOLEAN DEFAULT 1,
    can_insert    BOOLEAN DEFAULT 0,
    can_update    BOOLEAN DEFAULT 0,
    can_delete    BOOLEAN DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
CREATE TABLE IF NOT EXISTS user_favorites (
    favorite_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    query       TEXT NOT NULL,
    query_name  TEXT,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
"""

DEFAULT_RIGHTS = {"select": True, "insert": False, "update": False, "delete": False}
OPERATIONS = tuple(DEFAULT_RIGHTS)


class UserStore:
    def __init__(self, path: Union[str, Path]):
        self.path = Path(path)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection that commits on success, rolls back on error, always closes."""
        conn = sqlite3.connect(self.path)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    # --- setup ------------------------------------------------------------
    def initialize(self, admin_username: str, admin_password: str) -> None:
        """Create tables and a default admin if there are no users yet."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)
            if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
                conn.execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, 'admin')",
                    (admin_username, hash_password(admin_password)),
                )
                log.info("Created default admin user %r", admin_username)

    # --- users ------------------------------------------------------------
    def create_user(self, username: str, password: str, role: str = "user") -> User:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, hash_password(password), role),
            )
            return User(cursor.lastrowid, username, role)

    def authenticate(self, username: str, password: str) -> Optional[User]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT user_id, password, role FROM users WHERE username = ?", (username,)
            ).fetchone()
            if row is None:
                return None
            user_id, stored, role = row
            if is_hashed(stored):
                ok = verify_password(password, stored)
            else:
                # Legacy plain-text password: accept once and upgrade to a hash.
                ok = password == stored
                if ok:
                    conn.execute(
                        "UPDATE users SET password = ? WHERE user_id = ?",
                        (hash_password(password), user_id),
                    )
                    log.info("Upgraded password storage for user %r", username)
        return User(user_id, username, role) if ok else None

    # --- preferences ------------------------------------------------------
    def get_preferences(self, user_id: int) -> Preferences:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT last_db_path, pdf_export_path FROM user_preferences WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return Preferences(*row) if row else Preferences()

    def save_preferences(self, user_id: int, prefs: Preferences) -> None:
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO user_preferences (user_id, last_db_path, pdf_export_path)
                   VALUES (?, ?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET
                       last_db_path = excluded.last_db_path,
                       pdf_export_path = excluded.pdf_export_path""",
                (user_id, prefs.last_db_path, prefs.export_dir),
            )

    # --- favorites --------------------------------------------------------
    def list_favorites(self, user_id: int) -> List[Favorite]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT favorite_id, query, query_name FROM user_favorites
                   WHERE user_id = ? ORDER BY created_at DESC, favorite_id DESC""",
                (user_id,),
            ).fetchall()
        return [Favorite(*row) for row in rows]

    def add_favorite(self, user_id: int, query: str, name: Optional[str]) -> Favorite:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO user_favorites (user_id, query, query_name) VALUES (?, ?, ?)",
                (user_id, query, name or None),
            )
            return Favorite(cursor.lastrowid, query, name or None)

    def delete_favorite(self, user_id: int, favorite_id: int) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM user_favorites WHERE user_id = ? AND favorite_id = ?",
                (user_id, favorite_id),
            )

    # --- permissions ------------------------------------------------------
    def get_permission(self, user_id: int, table: str, operation: str) -> bool:
        """Return whether ``user_id`` may run ``operation`` on ``table``.

        Creates the default rule for the table if the user has none yet.
        """
        if operation not in OPERATIONS:
            raise ValueError(f"Unknown operation: {operation}")
        column = f"can_{operation}"  # safe: operation is whitelisted above
        with self._connect() as conn:
            row = conn.execute(
                f"SELECT {column} FROM user_permissions WHERE user_id = ? AND table_name = ?",
                (user_id, table),
            ).fetchone()
            if row is not None:
                return bool(row[0])
            conn.execute(
                """INSERT INTO user_permissions
                   (user_id, table_name, can_select, can_insert, can_update, can_delete)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, table, *(int(DEFAULT_RIGHTS[op]) for op in OPERATIONS)),
            )
        return DEFAULT_RIGHTS[operation]

    def set_permission(self, user_id: int, table: str, **rights: bool) -> None:
        """Set rights, e.g. ``set_permission(2, "tasks", insert=True)``."""
        self.get_permission(user_id, table, "select")  # ensure the row exists
        unknown = set(rights) - set(OPERATIONS)
        if unknown:
            raise ValueError(f"Unknown operations: {sorted(unknown)}")
        with self._connect() as conn:
            for op, allowed in rights.items():
                conn.execute(
                    f"UPDATE user_permissions SET can_{op} = ? "
                    "WHERE user_id = ? AND table_name = ?",
                    (int(allowed), user_id, table),
                )
