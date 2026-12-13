import sqlite3

from sql_viewer.models import Preferences
from sql_viewer.storage.user_store import UserStore


def test_default_admin_is_created_once(store):
    store.initialize("admin", "other")  # second call must not add another admin
    admin = store.authenticate("admin", "secret")
    assert admin is not None and admin.is_admin
    assert store.authenticate("admin", "other") is None


def test_password_is_not_stored_in_plain_text(store):
    with sqlite3.connect(store.path) as conn:
        stored = conn.execute("SELECT password FROM users").fetchone()[0]
    assert stored != "secret"


def test_legacy_plain_text_password_is_upgraded(tmp_path):
    path = tmp_path / "legacy.db"
    s = UserStore(path)
    s.initialize("admin", "x")
    with sqlite3.connect(path) as conn:
        conn.execute("INSERT INTO users (username, password) VALUES ('old', 'plain123')")
    assert s.authenticate("old", "plain123") is not None
    with sqlite3.connect(path) as conn:
        stored = conn.execute("SELECT password FROM users WHERE username='old'").fetchone()[0]
    assert stored.startswith("pbkdf2_sha256$")
    assert s.authenticate("old", "plain123") is not None


def test_unknown_user(store):
    assert store.authenticate("ghost", "x") is None


def test_preferences_roundtrip(store):
    user = store.create_user("ira", "pw")
    assert store.get_preferences(user.user_id) == Preferences()
    store.save_preferences(user.user_id, Preferences("/a.db", "/exports"))
    store.save_preferences(user.user_id, Preferences("/b.db", "/exports"))
    assert store.get_preferences(user.user_id) == Preferences("/b.db", "/exports")


def test_favorites(store):
    user = store.create_user("ira", "pw")
    first = store.add_favorite(user.user_id, "SELECT 1", "one")
    store.add_favorite(user.user_id, "SELECT * FROM employees WHERE salary > 1000", "")
    favorites = store.list_favorites(user.user_id)
    assert [f.query for f in favorites] == [
        "SELECT * FROM employees WHERE salary > 1000", "SELECT 1"]
    assert favorites[0].display_name.startswith("SELECT * FROM employees")
    store.delete_favorite(user.user_id, first.favorite_id)
    assert len(store.list_favorites(user.user_id)) == 1


def test_default_permissions(store):
    user = store.create_user("ira", "pw")
    assert store.get_permission(user.user_id, "tasks", "select") is True
    assert store.get_permission(user.user_id, "tasks", "delete") is False
    store.set_permission(user.user_id, "tasks", delete=True)
    assert store.get_permission(user.user_id, "tasks", "delete") is True
