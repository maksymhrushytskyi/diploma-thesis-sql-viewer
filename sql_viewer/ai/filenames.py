"""Readable export file names, suggested by the LLM with a timestamp fallback."""

import logging
import re
from datetime import datetime
from typing import Optional

from sql_viewer.ai import prompts
from sql_viewer.ai.client import AIError, LLMClient

log = logging.getLogger(__name__)

_INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
MAX_LENGTH = 80


def sanitize_filename(name: str) -> str:
    name = name.strip().strip("'\"`").splitlines()[0] if name.strip() else ""
    name = re.sub(r"\.(pdf|docx|xlsx)$", "", name, flags=re.I)
    name = _INVALID.sub("_", name).replace(" ", "_")
    name = re.sub(r"_+", "_", name).strip("._")
    return name[:MAX_LENGTH]


def fallback_name(now: Optional[datetime] = None) -> str:
    return f"sql_export_{(now or datetime.now()):%Y%m%d_%H%M%S}"


def suggest_filename(query: str, extension: str, client: Optional[LLMClient] = None) -> str:
    """Return ``<name>.<extension>`` describing ``query``."""
    extension = extension.lstrip(".")
    try:
        answer = (client or LLMClient()).chat(
            prompts.FILENAME_SYSTEM, f"Створи назву файлу для запиту: {query}"
        )
        name = sanitize_filename(answer)
    except AIError as error:
        log.info("Using fallback file name: %s", error)
        name = ""
    return f"{name or fallback_name()}.{extension}"
