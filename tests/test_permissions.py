import pytest

from sql_viewer.models import User
from sql_viewer.security.permissions import PermissionChecker, parse_statement


@pytest.mark.parametrize("sql, expected", [
    ("SELECT * FROM employees", ("select", "employees")),
    ("select name\nfrom `Employees` where id=1", ("select", "employees")),
    ("WITH t AS (SELECT 1) SELECT * FROM t", ("select", "t")),
    ("INSERT INTO tasks(name) VALUES ('a')", ("insert", "tasks")),
    ("INSERT OR REPLACE INTO tasks VALUES (1)", ("insert", "tasks")),
    ("UPDATE tasks SET done=1", ("update", "tasks")),
    ('DELETE FROM "tasks" WHERE id=2', ("delete", "tasks")),
    ("DROP TABLE tasks", (None, None)),
    ("SELECT 1", ("select", None)),
])
def test_parse_statement(sql, expected):
    assert parse_statement(sql) == expected


def test_admin_can_do_anything(store):
    admin = store.authenticate("admin", "secret")
    assert PermissionChecker(store).is_allowed(admin, "DROP TABLE tasks")


def test_regular_user_defaults(store):
    user = store.create_user("ira", "pw")
    checker = PermissionChecker(store)
    assert checker.is_allowed(user, "SELECT * FROM tasks")
    assert not checker.is_allowed(user, "DELETE FROM tasks")
    assert not checker.is_allowed(user, "DROP TABLE tasks")


def test_every_statement_is_checked(store):
    """A forbidden statement hidden after an allowed one must be blocked."""
    user = store.create_user("ira", "pw")
    assert not PermissionChecker(store).is_allowed(
        user, "SELECT * FROM tasks; DELETE FROM tasks"
    )


def test_granted_right(store):
    user = store.create_user("ira", "pw")
    store.set_permission(user.user_id, "tasks", insert=True)
    assert PermissionChecker(store).is_allowed(user, "INSERT INTO tasks VALUES (1)")


def test_anonymous_and_empty(store):
    checker = PermissionChecker(store)
    assert not checker.is_allowed(None, "SELECT 1")
    assert not checker.is_allowed(User(1, "x"), "   ")
