"""Per-user query history stored as a JSON file."""

import json
import logging
from pathlib import Path
from typing import List, Union

log = logging.getLogger(__name__)


class QueryHistory:
    def __init__(self, path: Union[str, Path], limit: int = 50):
        self.path = Path(path)
        self.limit = limit
        self.items: List[str] = []

    def load(self) -> List[str]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.items = [q for q in data if isinstance(q, str)][: self.limit]
        except FileNotFoundError:
            self.items = []
        except (OSError, ValueError) as error:
            log.warning("Could not read history %s: %s", self.path, error)
            self.items = []
        return self.items

    def add(self, query: str) -> bool:
        """Put ``query`` at the top. Returns ``False`` if it was already there."""
        query = query.strip()
        if not query or (self.items and self.items[0] == query):
            return False
        if query in self.items:
            self.items.remove(query)
        self.items.insert(0, query)
        del self.items[self.limit:]
        self.save()
        return True

    def clear(self) -> None:
        self.items = []
        self.save()

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(
                json.dumps(self.items, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError as error:
            log.warning("Could not save history %s: %s", self.path, error)
