"""Word (.docx) export via python-docx."""

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from sql_viewer.export.common import TITLE, timestamp_text
from sql_viewer.models import TableData


def _format_cell(cell, size, bold=False):
    for paragraph in cell.paragraphs:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in paragraph.runs:
            run.font.size = Pt(size)
            run.font.bold = bold


def export_word(path, data: TableData) -> None:
    doc = Document()
    doc.add_heading(TITLE, 0)
    doc.add_paragraph(f"SQL запит: {data.query}")
    doc.add_paragraph(f"Час створення: {timestamp_text()}")
    doc.add_paragraph("")

    table = doc.add_table(rows=len(data.rows) + 1, cols=len(data.headers))
    table.style = "Table Grid"
    for col, header in enumerate(data.headers):
        cell = table.rows[0].cells[col]
        cell.text = header
        _format_cell(cell, 11, bold=True)
    for row_index, row in enumerate(data.rows, start=1):
        for col, value in enumerate(row):
            cell = table.rows[row_index].cells[col]
            cell.text = value
            _format_cell(cell, 10)

    doc.save(str(path))
