"""Small helpers shared across modules."""

import logging

from sql_viewer.config import LIST_PREVIEW_LENGTH


def preview(text: str, length: int = LIST_PREVIEW_LENGTH) -> str:
    """Shorten a query for display in a list, adding an ellipsis if cut."""
    text = " ".join(text.split())
    return text if len(text) <= length else text[:length] + "..."


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
