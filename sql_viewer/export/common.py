from datetime import datetime

HEADER_COLOR = "1976D2"
TITLE = "Результати SQL-запиту"


def timestamp_text() -> str:
    return datetime.now().strftime("%d.%m.%Y %H:%M:%S")
