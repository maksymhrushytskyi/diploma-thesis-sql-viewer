from sql_viewer.storage.history import QueryHistory


def test_add_moves_to_top_and_persists(tmp_path):
    path = tmp_path / "h" / "history.json"
    history = QueryHistory(path, limit=3)
    for q in ("A", "B", "A", "C", "D"):
        history.add(q)
    assert history.items == ["D", "C", "A"]
    assert QueryHistory(path).load() == ["D", "C", "A"]


def test_repeat_of_latest_is_ignored(tmp_path):
    history = QueryHistory(tmp_path / "h.json")
    assert history.add("SELECT 1")
    assert not history.add("SELECT 1")


def test_clear_and_corrupt_file(tmp_path):
    path = tmp_path / "h.json"
    history = QueryHistory(path)
    history.add("x")
    history.clear()
    assert QueryHistory(path).load() == []
    path.write_text("{not json", encoding="utf-8")
    assert QueryHistory(path).load() == []
