import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.main import app
from backend.schemas.course import CourseStatus
from backend.services import accounts, storage
from tests.conftest import make_landscape

client = TestClient(app, headers={"Authorization": "Bearer test-api-token"})


@pytest.fixture
def public(monkeypatch):
    monkeypatch.setenv("APP_MODE", "public")
    get_settings.cache_clear()


def sign_in(subject, email=None, name="Ana", issuer="https://accounts.example", verified=True):
    email = email or f"{subject}@example.org"  # ana@example.org is an administrator (conftest)
    r = client.post("/account", json={"issuer": issuer, "subject": subject, "email": email, "email_verified": verified, "name": name})
    assert r.status_code == 200
    return r.json(), {"X-Account-Id": r.json()["id"]}


@pytest.fixture
def ana(public, tmp_path):
    """An administrator with one finished tutorial."""
    account, headers = sign_in("ana")
    image = make_landscape(tmp_path / "a.png").read_bytes()
    art = client.post("/artworks", files={"file": ("a.png", image, "image/png")}, headers=headers).json()["id"]
    course = client.post("/courses", json={"artwork_id": art, "materials": {}}, headers=headers).json()["id"]
    assert client.get(f"/courses/{course}", headers=headers).json()["status"] == "done"
    return {"id": account["id"], "headers": headers, "artwork": art, "course": course}


def test_same_person_keeps_the_same_account(public):
    first, _ = sign_in("ana")
    second, _ = sign_in("ana", email="new@example.org", name="Ana B.")
    other_provider, _ = sign_in("ana", issuer="https://other.example")
    assert first["id"] == second["id"] != other_provider["id"]
    assert (second["email"], second["plan"], second["created_at"]) == ("new@example.org", "free", first["created_at"])


@pytest.mark.parametrize("header", [{}, {"X-Account-Id": ""}, {"X-Account-Id": "0" * 32}, {"X-Account-Id": "../accounts"}])
def test_public_mode_requires_an_account(ana, header):
    c, a = ana["course"], ana["artwork"]
    for method, path in _routes(c, a):
        r = client.request(method, path, headers=header)
        assert r.status_code == 401, (method, path)


def _routes(course, artwork):
    """Every route about a course, an artwork or an account, read from the app itself, so that a future route is covered too."""
    schema = app.openapi()["paths"]
    for path, methods in schema.items():
        if path.startswith(("/courses", "/artworks", "/bank", "/account")) and (path, methods.keys() - {"post"}) != ("/account", {"delete"}):
            url = path.replace("{course_id}", course).replace("{artwork_id}", artwork).replace("{path}", "course.json").replace("{bank_id}", "1")
            yield from ((m.upper(), url) for m in methods)


def test_other_people_see_nothing(ana):
    _, ben = sign_in("ben")
    body = {"json": {"current_step": 1, "language": "fr", "title": "x"}}
    tried = 0
    for method, path in _routes(ana["course"], ana["artwork"]):
        if ana["course"] in path or ana["artwork"] in path:
            assert client.request(method, path, headers=ben, **body).status_code in (403, 404), (method, path)
            tried += 1
    assert tried >= 9
    assert client.get("/courses", headers=ben).json() == []
    r = client.post("/courses", json={"artwork_id": ana["artwork"], "materials": {}}, headers=ben)
    assert r.status_code == 403


def test_owner_has_access(ana):
    c = ana["course"]
    assert [x["id"] for x in client.get("/courses", headers=ana["headers"]).json()] == [c]
    for path in (f"/courses/{c}/export.pdf", f"/courses/{c}/files/stages/prompts.json", f"/courses/{c}/progress",
                 f"/artworks/{ana['artwork']}/image"):
        assert client.get(path, headers=ana["headers"]).status_code == 200, path


def test_tutorials_made_in_local_mode_stay_hidden_in_public(ana):
    course = storage.get_course(ana["course"])
    course.owner = None
    storage.save_course(course)
    assert client.get("/courses", headers=ana["headers"]).json() == []
    assert client.get(f"/courses/{ana['course']}", headers=ana["headers"]).status_code == 404


def test_delete_account_erases_everything_of_that_person_only(ana, tmp_path):
    _, ben = sign_in("other")
    image = make_landscape(tmp_path / "b.png").read_bytes()
    kept = client.post("/artworks", files={"file": ("b.png", image, "image/png")}, headers=ben).json()["id"]
    assert client.delete("/account", headers=ana["headers"]).status_code == 204
    assert not storage.course_dir(ana["course"]).exists() and not storage.artwork_dir(ana["artwork"]).exists()
    assert client.get("/courses", headers=ana["headers"]).status_code == 401
    assert client.get(f"/artworks/{kept}", headers=ben).status_code == 200


def test_delete_waits_for_a_running_tutorial(ana):
    course = storage.get_course(ana["course"])
    course.status = CourseStatus.running
    storage.save_course(course)
    assert client.delete("/account", headers=ana["headers"]).status_code == 409
    course.created_at -= 2 * accounts.STUCK_AFTER  # interrupted by a restart: it must not block for ever
    storage.save_course(course)
    assert client.delete("/account", headers=ana["headers"]).status_code == 204


def test_no_accounts_in_local_mode():
    assert client.post("/account", json={"issuer": "x", "subject": "y"}).status_code == 409
    assert client.delete("/account").status_code == 409
    assert client.get("/courses").status_code == 200


def test_plans_are_public_information_for_the_landing_page(public):
    plans = client.get("/plans").json()
    assert plans[0]["id"] == "free" and plans[0]["price_eur_month"] == 0
    assert TestClient(app).get("/plans").status_code == 401  # but the API itself stays closed
