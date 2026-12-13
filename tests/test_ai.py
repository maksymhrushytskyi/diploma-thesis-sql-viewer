import re

import pytest

from sql_viewer.ai.client import AIError
from sql_viewer.ai.filenames import sanitize_filename, suggest_filename
from sql_viewer.ai.sql_generator import (
    SQLGenerator, classify_request, clean_sql_response, schema_to_text,
)
from sql_viewer.models import Column
from tests.conftest import FakeLLM

SCHEMA = {"employees": [Column("id", "INTEGER", True), Column("name", "TEXT")]}


def test_schema_to_text():
    assert schema_to_text(SCHEMA) == (
        "Table: employees\nColumns: id (INTEGER) PRIMARY KEY, name (TEXT)"
    )


@pytest.mark.parametrize("raw, expected", [
    ("SELECT 1", "SELECT 1"),
    ("```sql\nSELECT * FROM t;\n```", "SELECT * FROM t;"),
    ("Here you go:\n```\nSELECT 2\n```\nEnjoy", "SELECT 2"),
])
def test_clean_sql_response(raw, expected):
    assert clean_sql_response(raw) == expected


@pytest.mark.parametrize("text, expected", [
    ("", False),
    ("ab", False),
    ("SELECT * FROM t", True),
    ("покажи всіх працівників", True),
    ("скільки завдань виконано", True),
    ("привіт друже", None),
])
def test_classify_request(text, expected):
    assert classify_request(text) is expected


def test_generate_uses_schema_and_cleans_answer():
    llm = FakeLLM("```sql\nSELECT name FROM employees\n```")
    sql = SQLGenerator(llm).generate("покажи імена", SCHEMA)
    assert sql == "SELECT name FROM employees"
    assert "Table: employees" in llm.calls[0][1]


def test_generate_without_tables_fails():
    with pytest.raises(AIError):
        SQLGenerator(FakeLLM()).generate("покажи", {})


def test_validation_asks_llm_only_when_unsure():
    llm = FakeLLM("NOT_QUERY")
    generator = SQLGenerator(llm)
    assert generator.validate_request("покажи дані")[0] is True
    assert llm.calls == []
    assert generator.validate_request("привіт друже")[0] is False
    assert generator.validate_request("ab")[0] is False


def test_validation_does_not_block_when_llm_is_down():
    assert SQLGenerator(FakeLLM(error=AIError("down"))).validate_request("привіт друже")[0]


def test_sanitize_filename():
    assert sanitize_filename('"Список працівників.pdf"') == "Список_працівників"
    assert sanitize_filename("a/b:c*?.xlsx\nextra line") == "a_b_c"


def test_suggest_filename_falls_back_to_timestamp():
    name = suggest_filename("SELECT 1", "docx", client=FakeLLM(error=AIError("down")))
    assert re.fullmatch(r"sql_export_\d{8}_\d{6}\.docx", name)


def test_suggest_filename_from_llm():
    assert suggest_filename("SELECT 1", ".xlsx", client=FakeLLM("Звіт_по_задачах")) == \
        "Звіт_по_задачах.xlsx"
