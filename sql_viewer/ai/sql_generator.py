"""Natural language → SQL using the LLM."""

import logging
import re
from typing import Dict, List, Optional, Tuple

from sql_viewer.ai import prompts
from sql_viewer.ai.client import AIError, LLMClient
from sql_viewer.models import Column

log = logging.getLogger(__name__)

SQL_KEYWORDS = ("select", "insert", "update", "delete", "create", "alter", "drop", "with")
QUESTION_WORDS = (
    "хто", "що", "де", "коли", "скільки", "як", "чому", "покажи", "знайди", "список",
    "виведи", "дані", "інформація", "таблиц", "запис", "рядок",
    "show", "find", "list", "how many", "which", "who", "what",
)
MIN_LENGTH = 3


def schema_to_text(schema: Dict[str, List[Column]]) -> str:
    blocks = []
    for table, columns in schema.items():
        described = ", ".join(
            f"{c.name} ({c.type})" + (" PRIMARY KEY" if c.primary_key else "") for c in columns
        )
        blocks.append(f"Table: {table}\nColumns: {described}")
    return "\n\n".join(blocks)


def clean_sql_response(text: str) -> str:
    """Strip markdown fences and surrounding chatter from a model answer."""
    fenced = re.search(r"```(?:sql)?\s*(.*?)```", text, re.I | re.S)
    if fenced:
        text = fenced.group(1)
    return text.strip().strip("`").strip()


def classify_request(text: str) -> Optional[bool]:
    """Cheap local check whether ``text`` is a request about data.

    Returns ``True``/``False`` when sure, ``None`` when the LLM should decide.
    """
    text = (text or "").strip().lower()
    if len(text) < MIN_LENGTH:
        return False
    words = set(re.findall(r"\w+", text))
    if words & set(SQL_KEYWORDS):
        return True
    if any(word in text for word in QUESTION_WORDS):
        return True
    return None


class SQLGenerator:
    def __init__(self, client: Optional[LLMClient] = None):
        self.client = client or LLMClient()

    def validate_request(self, text: str) -> Tuple[bool, str]:
        verdict = classify_request(text)
        if verdict is False and len((text or "").strip()) < MIN_LENGTH:
            return False, "Запит занадто короткий. Будь ласка, введіть більш детальний запит."
        if verdict is True:
            return True, "OK"
        try:
            answer = self.client.chat(prompts.VALIDATION_SYSTEM, text).upper()
        except AIError as error:
            # Don't block the user just because validation is unavailable.
            log.warning("Validation skipped: %s", error)
            return True, "OK"
        if "NOT_QUERY" in answer:
            return False, (
                "Ваш текст не схожий на запит до бази даних. "
                "Будь ласка, сформулюйте конкретний запит щодо даних."
            )
        return True, "OK"

    def generate(self, question: str, schema: Dict[str, List[Column]]) -> str:
        if not schema:
            raise AIError("У базі даних немає таблиць.")
        prompt = prompts.SQL_USER.format(schema=schema_to_text(schema), question=question)
        sql = clean_sql_response(self.client.chat(prompts.SQL_SYSTEM, prompt))
        if not sql:
            raise AIError("ШІ повернув порожній SQL-запит.")
        log.info("Generated SQL: %s", sql)
        return sql
