"""Access to the SQLite database the user is browsing."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Dict, List, Union

from sql_viewer.models import Column, QueryResult

SYSTEM_TABLES = {"sqlite_sequence"}


def split_statements(sql: str) -> List[str]:
    """Split a script into statements without breaking on ``;`` inside strings."""
    statements, current = [], ""
    for char in sql:
        current += char
        if char == ";" and sqlite3.complete_statement(current):
            statement = current.strip().rstrip(";").strip()
            if statement:
                statements.append(statement)
            current = ""
    tail = current.strip().rstrip(";").strip()
    if tail:
        statements.append(tail)
    return statements


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


class SQLiteDatabase:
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

    def list_tables(self, include_system: bool = False) -> List[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
        names = [row[0] for row in rows]
        if include_system:
            return names
        return [n for n in names if n not in SYSTEM_TABLES]

    def get_schema(self) -> Dict[str, List[Column]]:
        schema = {}
        with self._connect() as conn:
            for table in self.list_tables():
                info = conn.execute(f"PRAGMA table_info({quote_identifier(table)})").fetchall()
                # PRAGMA row: (cid, name, type, notnull, default_value, pk)
                schema[table] = [Column(name=r[1], type=r[2], primary_key=bool(r[5])) for r in info]
        return schema

    def select_all_query(self, table: str) -> str:
        return f"SELECT * FROM {quote_identifier(table)}"

    def execute(self, sql: str) -> QueryResult:
        """Run one or more statements in a single transaction.

        Returns the result set of the last statement that produced rows.
        Raises ``sqlite3.Error`` (after rolling back) if any statement fails.
        """
        result = QueryResult()
        with self._connect() as conn:
            cursor = conn.cursor()
            for statement in split_statements(sql):
                cursor.execute(statement)
                if cursor.description:
                    result = QueryResult(
                        columns=[d[0] for d in cursor.description],
                        rows=cursor.fetchall(),
                    )
        return result
