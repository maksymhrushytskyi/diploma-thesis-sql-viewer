"""Excel (.xlsx) export via openpyxl."""

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from sql_viewer.export.common import HEADER_COLOR
from sql_viewer.models import TableData

MIN_WIDTH, MAX_WIDTH = 10, 40


def export_excel(path, data: TableData) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "SQL Results"

    ws.append(data.headers)
    header_fill = PatternFill(start_color=HEADER_COLOR, end_color=HEADER_COLOR, fill_type="solid")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.fill = header_fill

    for row in data.rows:
        ws.append(row)

    for column in ws.columns:
        longest = max(len(str(cell.value or "")) for cell in column)
        ws.column_dimensions[column[0].column_letter].width = max(
            MIN_WIDTH, min(longest + 2, MAX_WIDTH)
        )
    ws.freeze_panes = "A2"

    wb.save(str(path))
