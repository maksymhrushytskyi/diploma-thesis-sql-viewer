import sqlite3

import pytest

from sql_viewer.db.sqlite_service import SQLiteDatabase, split_statements


def test_split_keeps_semicolons_inside_strings():
    sql = "INSERT INTO t VALUES ('a;b'); SELECT * FROM t;"
    assert split_statements(sql) == ["INSERT INTO t VALUES ('a;b')", "SELECT * FROM t"]


def test_split_without_trailing_semicolon():
    assert split_statements("SELECT 1") == ["SELECT 1"]
    assert split_statements("  ;  ") == []


def test_list_tables_hides_system_tables(sample_db):
    db = SQLiteDatabase(sample_db)
    assert db.list_tables() == ["departments", "employees"]
    assert "sqlite_sequence" in db.list_tables(include_system=True)


def test_schema(sample_db):
    columns = SQLiteDatabase(sample_db).get_schema()["employees"]
    assert [c.name for c in columns] == ["id", "name", "salary"]
    assert columns[0].primary_key and not columns[1].primary_key


def test_execute_select(sample_db):
    result = SQLiteDatabase(sample_db).execute("SELECT name FROM employees ORDER BY id")
    assert result.columns == ["name"]
    assert [r[0] for r in result.rows] == ["Олена", "Taras"]


def test_execute_script_returns_last_result(sample_db):
    db = SQLiteDatabase(sample_db)
    result = db.execute(
        "INSERT INTO departments (title) VALUES ('IT'); SELECT COUNT(*) AS n FROM departments"
    )
    assert result.columns == ["n"] and result.rows == [(1,)]


def test_failed_script_is_rolled_back(sample_db):
    db = SQLiteDatabase(sample_db)
    with pytest.raises(sqlite3.Error):
        db.execute("INSERT INTO departments (title) VALUES ('HR'); SELECT * FROM missing")
    assert db.execute("SELECT COUNT(*) FROM departments").rows == [(0,)]


def test_select_all_query_quotes_names():
    assert SQLiteDatabase(":memory:").select_all_query('my "table"') == \
        'SELECT * FROM "my ""table"""'
