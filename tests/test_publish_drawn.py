from datetime import datetime, timezone

import pytest

from backend.schemas.artwork import ArtworkRecord
from backend.schemas.course import Course, Published
from backend.schemas.materials import Materials
from backend.services import pictures, storage
from scripts import publish_drawn


class FakeBucket:
    def __init__(self):
        self.files = {}

    def sizes(self, folder):
        return {n: len(b) for n, b in self.files.items() if n.startswith(folder + "/")}

    def upload(self, name, file):
        self.files[name] = file.read_bytes()


def _course(id_, artwork, drawn=True, published=True, owner=None):
    return Course(id=id_, artwork_id=artwork, owner=owner, materials=Materials(), generated_by={"reconstruction": "drawn"} if drawn else {},
                  published=Published(title=id_, free=True, at=datetime.now(timezone.utc)) if published else None)


@pytest.fixture
def source(tmp_path):
    root = tmp_path / "trial"
    for course in (_course("duck", "a1"), _course("draft", "a2", published=False), _course("master", "a3", drawn=False)):
        (root / "courses" / course.id / "stages").mkdir(parents=True)
        (root / "artworks" / course.artwork_id).mkdir(parents=True)
        (root / "courses" / course.id / "course.json").write_text(course.model_dump_json())
        (root / "courses" / course.id / "stages" / "stage_01.png").write_bytes(b"stage")
        record = ArtworkRecord(id=course.artwork_id, filename="a.png", width=3, height=4)
        (root / "artworks" / course.artwork_id / "record.json").write_text(record.model_dump_json())
        (root / "artworks" / course.artwork_id / "original.png").write_bytes(b"picture")
    return root


def test_only_drawn_published_tutorials_are_sent_and_a_preview_sends_nothing(source, monkeypatch):
    bucket = FakeBucket()
    monkeypatch.setattr(pictures, "bucket", lambda: bucket)
    storage.save_course(_course("old", "a0", drawn=False, owner="admin"))
    assert publish_drawn.publish(source, write=False) == 1
    assert not bucket.files and len(storage.list_courses()) == 1
    assert publish_drawn.publish(source, write=True, only="tropical") == 0 and not bucket.files
    assert publish_drawn.publish(source, write=True) == 1
    assert set(bucket.files) == {"artworks/a1/original.png", "courses/duck/stages/stage_01.png"}  # never the records
    assert {c.id for c in storage.list_courses(published=True)} == {"old", "duck"}
    assert storage.get_course("duck").owner == storage.get_artwork("a1").owner == "admin"


def test_nothing_is_sent_without_one_known_publisher(source, monkeypatch):
    monkeypatch.setattr(pictures, "bucket", FakeBucket)
    with pytest.raises(SystemExit):
        publish_drawn.publish(source, write=True)
