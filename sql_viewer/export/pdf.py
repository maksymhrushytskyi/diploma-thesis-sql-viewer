"""PDF export via ReportLab, with a Cyrillic-capable font on any OS."""

import logging
from pathlib import Path
from typing import Tuple
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape, portrait
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from sql_viewer.export.common import HEADER_COLOR, TITLE, timestamp_text
from sql_viewer.models import TableData

log = logging.getLogger(__name__)

# (regular, bold) candidates; the first pair that exists is used.
FONT_CANDIDATES = [
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf",
     "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
]

PAGE_MARGIN = 20 * mm
MAX_COLUMN_WIDTH = 160

_fonts = None


def _register_fonts() -> Tuple[str, str]:
    """Register a TrueType font once; fall back to Helvetica (no Cyrillic)."""
    global _fonts
    if _fonts:
        return _fonts
    for regular, bold in FONT_CANDIDATES:
        if Path(regular).exists() and Path(bold).exists():
            pdfmetrics.registerFont(TTFont("AppFont", regular))
            pdfmetrics.registerFont(TTFont("AppFont-Bold", bold))
            _fonts = ("AppFont", "AppFont-Bold")
            return _fonts
    log.warning("No TrueType font found; Cyrillic text in PDF may not render.")
    _fonts = ("Helvetica", "Helvetica-Bold")
    return _fonts


def _column_widths(data, available_width):
    widths = []
    for col in range(len(data[0])):
        longest = max(len(str(row[col])) for row in data)
        widths.append(min(40 + longest * 6, MAX_COLUMN_WIDTH))
    total = sum(widths)
    scale = min(1.0, available_width / total) if total else 1.0
    return [w * scale for w in widths], total


def export_pdf(path, data: TableData) -> None:
    font, font_bold = _register_fonts()
    table_rows = [data.headers] + data.rows

    portrait_width = A4[0] - 2 * PAGE_MARGIN
    _, natural_width = _column_widths(table_rows, portrait_width)
    pagesize = landscape(A4) if natural_width > portrait_width else portrait(A4)
    widths, _ = _column_widths(table_rows, pagesize[0] - 2 * PAGE_MARGIN)

    title_style = ParagraphStyle("Title", fontName=font_bold, fontSize=16, spaceAfter=10,
                                 textColor=colors.darkblue, alignment=1)
    body_style = ParagraphStyle("Body", fontName=font, fontSize=11, spaceAfter=8)

    table = Table(table_rows, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#" + HEADER_COLOR)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), font_bold),
        ("FONTSIZE", (0, 0), (-1, 0), 11),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
        ("FONTNAME", (0, 1), (-1, -1), font),
        ("FONTSIZE", (0, 1), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))

    doc = SimpleDocTemplate(str(path), pagesize=pagesize, leftMargin=PAGE_MARGIN,
                            rightMargin=PAGE_MARGIN, topMargin=PAGE_MARGIN,
                            bottomMargin=PAGE_MARGIN)
    doc.build([
        Paragraph(TITLE, title_style),
        Paragraph(f"<b>SQL запит:</b> {escape(data.query)}", body_style),
        Paragraph(f"<b>Час створення:</b> {timestamp_text()}", body_style),
        Spacer(1, 10),
        table,
    ])
