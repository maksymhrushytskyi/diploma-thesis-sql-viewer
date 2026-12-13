"""Plain data classes shared between layers."""

from dataclasses import dataclass, field
from typing import Any, List, Optional, Sequence


@dataclass(frozen=True)
class User:
    user_id: int
    username: str
    role: str = "user"

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


@dataclass(frozen=True)
class Column:
    name: str
    type: str
    primary_key: bool = False


@dataclass
class QueryResult:
    columns: List[str] = field(default_factory=list)
    rows: List[Sequence[Any]] = field(default_factory=list)

    @property
    def has_rows(self) -> bool:
        return bool(self.columns)


@dataclass
class Favorite:
    favorite_id: int
    query: str
    name: Optional[str] = None

    @property
    def display_name(self) -> str:
        from sql_viewer.utils import preview

        return self.name or preview(self.query)


@dataclass
class Preferences:
    last_db_path: Optional[str] = None
    export_dir: Optional[str] = None


@dataclass
class TableData:
    """Tabular data prepared for export (all values already converted to text)."""

    headers: List[str]
    rows: List[List[str]]
    query: str = ""
