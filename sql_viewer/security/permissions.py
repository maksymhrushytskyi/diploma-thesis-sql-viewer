"""Role- and table-based access control for SQL statements.

Admins may run anything. Other users get per-table rights stored in the user
database; when no rule exists yet a default one is created (SELECT allowed,
data changes denied). Statements other than SELECT/INSERT/UPDATE/DELETE are
admin-only.
"""

import re
from typing import Optional, Tuple

from sql_viewer.db.sqlite_service import split_statements
from sql_viewer.models import User

_IDENT = r"[\"`\[]?([\w.]+)[\"`\]]?"
_PATTERNS = {
    "select": re.compile(r"^\s*(?:select|with)\b.*?\bfrom\s+" + _IDENT, re.I | re.S),
    "insert": re.compile(r"^\s*insert\s+(?:or\s+\w+\s+)?into\s+" + _IDENT, re.I),
    "update": re.compile(r"^\s*update\s+(?:or\s+\w+\s+)?" + _IDENT, re.I),
    "delete": re.compile(r"^\s*delete\s+from\s+" + _IDENT, re.I),
}


def parse_statement(statement: str) -> Tuple[Optional[str], Optional[str]]:
    """Return ``(operation, table)`` for a single SQL statement.

    ``operation`` is one of select/insert/update/delete or ``None`` for any
    other statement. ``table`` is the first table referenced, lower-cased,
    or ``None`` if it could not be determined. This is a lightweight parser,
    not a full SQL grammar.
    """
    first_word = statement.strip().split(None, 1)[0].lower() if statement.strip() else ""
    operation = {"select": "select", "with": "select", "insert": "insert",
                 "update": "update", "delete": "delete"}.get(first_word)
    if operation is None:
        return None, None
    match = _PATTERNS[operation].search(statement)
    table = match.group(1).split(".")[-1].lower() if match else None
    return operation, table


class PermissionChecker:
    def __init__(self, user_store):
        self._store = user_store

    def is_allowed(self, user: Optional[User], query: str) -> bool:
        """Check every statement in ``query``; all of them must be allowed."""
        statements = split_statements(query)
        if not statements:
            return False
        return all(self._statement_allowed(user, s) for s in statements)

    def _statement_allowed(self, user: Optional[User], statement: str) -> bool:
        if user is None:
            return False
        if user.is_admin:
            return True
        operation, table = parse_statement(statement)
        if operation is None:
            return False
        if table is None:
            return operation == "select"
        return self._store.get_permission(user.user_id, table, operation)
