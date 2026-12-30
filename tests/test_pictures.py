import json
import shutil

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.main import app
from backend.schemas.course import Course
from backend.schemas.materials import Materials
from backend.services import pictures, pipeline, storage
from scripts import to_storage
from tests.conftest import make_landscape


class FakeSupabase:
    """The few Storage routes the app uses, in memory."""

    def __init__(self):
        self.files, self.buckets, self.down, self.calls = {}, [], False, []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path, method = request.url.path.removeprefix("/storage/v1"), request.method
        self.calls.append((method, path))
        assert request.headers["apikey"] == "sb_secret_x" and "authorization" not in request.headers
        if self.down:
            return httpx.Response(503)
        if path == "/bucket":
            if method == "POST":
                self.buckets.append(json.loads(request.content))
            return httpx.Response(200, json=self.buckets)
        if path == "/object/list/pictures":
            q = json.loads(request.content)
            prefix, entries = q["prefix"] + "/", {}
            for name, data in sorted(self.files.items()):
                if name.startswith(prefix):
                    head, _, rest = name[len(prefix):].partition("/")
                    entries[head] = {"name": head, "id": None if rest else name, "metadata": None if rest else {"size": len(data)}}
            return httpx.Response(200, json=list(entries.values())[q["offset"]:q["offset"] + q["limit"]])
        if method == "DELETE":
            for name in json.loads(request.content)["prefixes"]:
                del self.files[name]
            return httpx.Response(200, json=[])
        name = path.removeprefix("/object/pictures/")
        if method == "POST":
            self.files[name] = request.content
            return httpx.Response(200, json={})
        return httpx.Response(200, content=self.files[name]) if name in self.files else httpx.Response(404)


@pytest.fixture
def cloud(monkeypatch):
    fake = FakeSupabase()
    b = pictures.Bucket("https://x.supabase.co/", "sb_secret_x", httpx.MockTransport(fake))
    monkeypatch.setattr(pictures, "bucket", lambda: b)
    return fake


def _course(tmp_path) -> Course:
    artwork = storage.save_artwork("a.png", make_landscape(tmp_path / "a.png").read_bytes())
    course = Course(id=storage.new_course_id(), artwork_id=artwork.id, materials=Materials())
    storage.save_course(course)
    return pipeline.run_course(course.id)


def _lose_the_disk():
    for f in get_settings().data_dir.rglob("*"):
        if f.is_file() and f.name not in pictures.RECORDS:
            f.unlink()
    for d in get_settings().data_dir.glob("courses/*/stages"):
        shutil.rmtree(d)


def test_without_a_key_nothing_leaves_the_disk(tmp_path):
    assert pictures.bucket() is None
    course = _course(tmp_path)
    assert course.status == "done"
    storage.delete_course(course.id)


def test_a_new_server_finds_the_pictures_again(tmp_path, cloud):
    course = _course(tmp_path)
    before = {f.relative_to(get_settings().data_dir).as_posix(): f.read_bytes() for f in get_settings().data_dir.rglob("*")
              if f.is_file() and f.name not in pictures.RECORDS}
    assert cloud.files == before and not any(n.endswith(tuple(pictures.RECORDS)) for n in cloud.files)
    _lose_the_disk()
    web = TestClient(app, headers={"Authorization": "Bearer test-api-token"})
    image = course.steps[-1].stage_image
    assert web.get(f"/courses/{course.id}/files/{image}").content == before[f"courses/{course.id}/{image}"]
    assert web.get(f"/courses/{course.id}/original").content == before[f"artworks/{course.artwork_id}/original.png"]
    assert web.get(f"/courses/{course.id}/export.pdf").status_code == 200
    calls = len(cloud.calls)
    web.get(f"/courses/{course.id}/files/{image}")
    assert len(cloud.calls) == calls  # served from the disk from now on
    assert not any((get_settings().data_dir / "tmp").iterdir())


def test_an_interrupted_download_leaves_nothing_behind(tmp_path, cloud):
    course = _course(tmp_path)
    _lose_the_disk()
    real, names = pictures.Bucket.download, []

    def broken(self, name):
        names.append(name)
        if len(names) == 3:
            raise pictures.PictureStorageError("cut")
        return real(self, name)

    with pytest.MonkeyPatch.context() as m:
        m.setattr(pictures.Bucket, "download", broken)
        with pytest.raises(pictures.PictureStorageError):
            storage.open_course_dir(course.id)
    assert not (storage.course_dir(course.id) / "stages").exists()
    assert (storage.open_course_dir(course.id) / course.steps[-1].stage_image).exists()


def test_a_tutorial_survives_an_unreachable_bucket_and_is_sent_later(tmp_path, cloud):
    cloud.down = True
    assert _course(tmp_path).status == "done" and not cloud.files
    cloud.down = False
    count, size = to_storage.copy(write=False)
    assert count and size and not cloud.files  # a preview sends nothing
    assert to_storage.copy(write=True)[0] == count == len(cloud.files)
    assert to_storage.copy(write=True) == (0, 0)


def test_deleting_also_empties_the_bucket(tmp_path, cloud):
    course = _course(tmp_path)
    cloud.down = True
    with pytest.raises(pictures.PictureStorageError):
        storage.delete_course(course.id)
    assert storage.get_course(course.id)  # still there: it can be tried again
    cloud.down = False
    storage.delete_course(course.id)
    storage.delete_artwork(course.artwork_id)
    assert cloud.files == {}


def test_the_bucket_is_private_and_long_lists_are_read_whole(cloud, monkeypatch):
    b = pictures.bucket()
    b.create()
    b.create()
    assert [x["public"] for x in cloud.buckets] == [False]
    monkeypatch.setattr(pictures, "PAGE", 2)
    cloud.files = {f"courses/a/stages/{n}": b"12" for n in ("1.png", "2.png", "3.png", "all/1.jpg", "all/2.jpg")}
    assert b.sizes("courses/a/stages") == dict.fromkeys(cloud.files, 2)


def test_a_picture_added_later_reaches_a_server_that_already_has_the_folder(tmp_path, cloud):
    course = _course(tmp_path)
    folder = f"courses/{course.id}/stages"
    cloud.files[f"{folder}/part_00_0.png"] = b"new"
    assert (storage.course_dir(course.id) / "stages").exists()
    assert storage.course_file(course.id, "stages/part_00_0.png").read_bytes() == b"new"
    cloud.calls.clear()
    storage.course_file(course.id, "stages/part_00_0.png")
    assert not cloud.calls  # from now on it is on the disk
    for absent in ("stages/part_00_9.png", "../../secret.png"):
        with pytest.raises(storage.NotFoundError):
            storage.course_file(course.id, absent)
