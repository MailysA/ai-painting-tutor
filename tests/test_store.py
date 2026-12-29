import json

import pytest

from backend.config import get_settings
from backend.services import store as module
from backend.services.store import FileStore, store
from scripts import to_database


@pytest.mark.parametrize("bad", ["", "..", "../x", "a/../b", "a/b/c", "/a", "a/", "a.json", "a b"])
def test_an_id_can_never_leave_its_folder(bad):
    for call in (lambda: store().get("courses", bad), lambda: store().put("courses", bad, {}), lambda: store().delete("courses", bad)):
        with pytest.raises(KeyError):
            call()


def test_records_are_found_by_owner_and_publication():
    s = store()
    s.put("courses", "a", {"owner": "ana", "published": None, "title": "Été"}, "ana")
    s.put("courses", "b", {"owner": "ben", "published": {"title": "x"}}, "ben")
    s.put("courses", "b", {"owner": "ben", "published": {"title": "y"}}, "ben")  # replaced, not doubled
    s.put("progress", "ana/b", {"course_id": "b"}, "ana")
    assert s.get("courses", "a")["title"] == "Été" and s.get("courses", "z") is None
    assert [i for i, _ in s.all("courses", "ana")] == ["a"] and s.all("courses", published=True) == [("b", {"owner": "ben", "published": {"title": "y"}})]
    assert [i for i, _ in s.all("progress", "ana")] == ["ana/b"] and s.all("progress", "ben") == []
    s.delete("courses", "a")
    s.delete("courses", "a")
    assert [i for i, _ in s.all("courses")] == ["b"]


def test_the_lock_can_be_taken_again_after_an_error():
    with pytest.raises(ValueError):
        with store().lock():
            raise ValueError
    with store().lock():
        store().put("usage", "2026-01-01", {"courses": []})


def test_copy_to_the_database_keeps_what_is_already_there(monkeypatch):
    files = FileStore()
    files.put("courses", "a", {"owner": "ana", "published": None})
    files.put("progress", "ana/a", {"course_id": "a"})
    target = {("courses", "old"): ({"owner": None}, None)}

    class Memory:
        def all(self, collection, owner=None, published=False):
            return [(i, d) for (c, i), (d, _) in target.items() if c == collection]

        def put(self, collection, id_, data, owner=None):
            target[collection, id_] = (data, owner)

    monkeypatch.setattr(to_database, "store", Memory)
    assert to_database.copy(write=False)["courses"] == (1, 1) and len(target) == 1  # a preview writes nothing
    to_database.copy(write=True)
    assert target["courses", "a"][1] == target["progress", "ana/a"][1] == "ana" and ("courses", "old") in target
    assert to_database.copy(write=True)["courses"] == (0, 2)
    assert json.loads((get_settings().data_dir / "courses/a/course.json").read_text())["owner"] == "ana"


def test_the_table_is_closed_to_supabase_web_access():
    assert "enable row level security" in module.SCHEMA and "create policy" not in module.SCHEMA
    assert "create schema if not exists app" in module.SCHEMA  # not "public", which Supabase serves on the web


def test_daily_counts_saved_as_a_list_are_still_read():
    folder = get_settings().data_dir / "usage"
    folder.mkdir(parents=True)
    (folder / "2026-12-28.json").write_text('["a", "b"]')
    assert FileStore().get("usage", "2026-12-28") == {"courses": ["a", "b"]} == dict(FileStore().all("usage"))["2026-12-28"]
