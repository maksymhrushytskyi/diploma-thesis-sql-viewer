import sqlite3

import pytest

from sql_viewer.storage.user_store import UserStore


class FakeLLM:
    """Stand-in for LLMClient that returns canned answers and records prompts."""

    def __init__(self, *answers, error=None):
        self.answers = list(answers)
        self.error = error
        self.calls = []

    def chat(self, system, user):
        self.calls.append((system, user))
        if self.error:
            raise self.error
        return self.answers.pop(0)


@pytest.fixture
def store(tmp_path):
    s = UserStore(tmp_path / "users.db")
    s.initialize("admin", "secret")
    return s


@pytest.fixture
def sample_db(tmp_path):
    path = tmp_path / "sample.db"
    with sqlite3.connect(path) as conn:
        conn.executescript(
            """
            CREATE TABLE employees (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, salary REAL);
            INSERT INTO employees (name, salary) VALUES ('Олена', 1000), ('Taras', 1500);
            CREATE TABLE departments (id INTEGER PRIMARY KEY, title TEXT);
            """
        )
    conn.close()
    return path
