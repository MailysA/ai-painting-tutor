from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.main import app
from backend.schemas.account import SignIn
from backend.schemas.course import Course, CourseStatus
from backend.schemas.materials import Materials
from backend.services import accounts, pipeline, quota, storage
from tests.conftest import make_landscape

client = TestClient(app, headers={"Authorization": "Bearer test-api-token"})


@pytest.fixture
def image(tmp_path):
    return make_landscape(tmp_path / "a.png").read_bytes()


class Admin:
    def __init__(self, name, image):
        self.account = accounts.sign_in(SignIn(issuer="test", subject=name, email=f"{name}@example.org", email_verified=True))
        self.headers = {"X-Account-Id": self.account.id}
        self.artwork = client.post("/artworks", files={"file": ("a.png", image, "image/png")}, headers=self.headers).json()["id"]

    def start(self):
        return client.post("/courses", json={"artwork_id": self.artwork, "materials": {}}, headers=self.headers)

    def remaining(self):
        return client.get("/courses/quota", headers=self.headers).json()["remaining"]


@pytest.fixture
def ana(monkeypatch, image):
    monkeypatch.setenv("APP_MODE", "public")
    monkeypatch.setenv("GLOBAL_DAILY_COURSE_LIMIT", "3")
    get_settings.cache_clear()
    monkeypatch.setattr(pipeline, "run_course", lambda course_id: None)
    return Admin("ana", image)


def test_local_mode_has_no_limit(image, monkeypatch):
    monkeypatch.setattr(pipeline, "run_course", lambda course_id: None)
    monkeypatch.setenv("GLOBAL_DAILY_COURSE_LIMIT", "1")
    get_settings.cache_clear()
    art = client.post("/artworks", files={"file": ("a.png", image, "image/png")}).json()["id"]
    assert [client.post("/courses", json={"artwork_id": art, "materials": {}}).status_code for _ in range(3)] == [202] * 3
    assert client.get("/courses/quota").json() == {"limit": None, "remaining": None}
    assert not (get_settings().data_dir / "usage").exists()


def test_the_limit_is_shared_by_all_administrators(ana, image):
    other = Admin("other", image)
    assert [a.start().status_code for a in (ana, ana, other, other)] == [202, 202, 202, 429]
    assert ana.remaining() == other.remaining() == 0
    assert len(storage.list_courses()) == 3  # the refused one leaves nothing behind


def test_failed_course_is_given_back(ana):
    course = storage.get_course(ana.start().json()["id"])
    assert ana.remaining() == 2
    course.status = CourseStatus.failed
    storage.save_course(course)
    assert ana.remaining() == 3


def test_a_new_day_starts_from_zero(ana, monkeypatch):
    monkeypatch.setattr(quota, "_today", lambda: "2026-03-31")
    ana.start()
    monkeypatch.setattr(quota, "_today", lambda: "2026-04-01")
    assert ana.remaining() == 3 and ana.start().status_code == 202
    assert [p.name for p in (get_settings().data_dir / "usage").glob("*.json")] == ["2026-04-01.json"]


def test_simultaneous_requests_cannot_exceed_the_limit(ana):
    def attempt(i):
        try:
            quota.save_new_course(Course(id=f"c{i}", artwork_id=ana.artwork, materials=Materials()), ana.account)
            return True
        except quota.QuotaExceededError:
            return False

    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(attempt, range(16))) == 3
