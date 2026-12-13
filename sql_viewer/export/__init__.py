"""Exporters that turn query results into PDF, Word and Excel files."""

from sql_viewer.export.excel import export_excel
from sql_viewer.export.pdf import export_pdf
from sql_viewer.export.word import export_word

EXPORTERS = {
    "pdf": export_pdf,
    "docx": export_word,
    "xlsx": export_excel,
}

__all__ = ["EXPORTERS", "export_excel", "export_pdf", "export_word"]
