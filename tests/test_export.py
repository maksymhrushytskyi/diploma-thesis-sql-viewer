import pytest
from docx import Document
from openpyxl import load_workbook

from sql_viewer.export import export_excel, export_pdf, export_word
from sql_viewer.models import TableData

DATA = TableData(
    headers=["id", "name"],
    rows=[["1", "Олена"], ["2", "Taras <b>&"]],
    query="SELECT id, name FROM employees WHERE name LIKE '%a%'",
)


def test_excel(tmp_path):
    path = tmp_path / "out.xlsx"
    export_excel(path, DATA)
    ws = load_workbook(path).active
    assert [c.value for c in ws[1]] == ["id", "name"]
    assert ws["B2"].value == "Олена"


def test_word(tmp_path):
    path = tmp_path / "out.docx"
    export_word(path, DATA)
    table = Document(path).tables[0]
    assert [c.text for c in table.rows[0].cells] == ["id", "name"]
    assert table.rows[2].cells[1].text == "Taras <b>&"


@pytest.mark.parametrize("columns", [2, 20])
def test_pdf(tmp_path, columns):
    """Narrow tables go portrait, wide ones landscape; both must build."""
    data = TableData(
        headers=[f"column_{i}" for i in range(columns)],
        rows=[["value"] * columns],
        query=DATA.query + " <special>",
    )
    path = tmp_path / "out.pdf"
    export_pdf(path, data)
    assert path.read_bytes().startswith(b"%PDF")
