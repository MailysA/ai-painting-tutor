import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.services import feedback, storage
from tests.test_accounts import ana, public, sign_in  # noqa: F401  (fixtures: an administrator with a finished tutorial)
from tests.test_gallery import finish

client = TestClient(app, headers={"Authorization": "Bearer test-api-token"})
REMARK = {"step": 2, "reason": "instructions", "text": " Où commence la montagne ? "}


@pytest.fixture
def gallery_course(ana):  # noqa: F811
    finish(ana["course"])
    r = client.post(f"/courses/{ana['course']}/publication", json={"title": "Lac", "free": True, "artist": "Ana", "rights_confirmed": True}, headers=ana["headers"])
    assert r.status_code == 200
    return ana


def leave(course, headers, **changes):
    return client.post(f"/courses/{course}/feedback", json=REMARK | changes, headers=headers).status_code


def test_a_learner_writes_and_the_administrator_reads(gallery_course):
    _, learner = sign_in("leo", name="Leo")
    assert leave(gallery_course["course"], learner) == 204
    r, = client.get("/feedback", headers=gallery_course["headers"]).json()
    assert (r["text"], r["step"], r["course_title"], r["name"], r["email"], r["handled"]) == ("Où commence la montagne ?", 2, "Lac", "Leo", "leo@example.org", False)
    assert r["step_title"]
    assert client.put(f"/feedback/{r['id']}", json={"handled": True}, headers=gallery_course["headers"]).json()["handled"]
    assert leave(gallery_course["course"], learner, text="Encore") == 204
    assert [x["text"] for x in client.get("/feedback", headers=gallery_course["headers"]).json()] == ["Encore", "Où commence la montagne ?"]
    assert client.delete(f"/feedback/{r['id']}", headers=gallery_course["headers"]).status_code == 204
    assert len(client.get("/feedback", headers=gallery_course["headers"]).json()) == 1


def test_learners_cannot_read_or_change_remarks(gallery_course):
    _, learner = sign_in("leo")
    leave(gallery_course["course"], learner)
    id_ = client.get("/feedback", headers=gallery_course["headers"]).json()[0]["id"]
    assert client.get("/feedback").status_code == 401
    assert client.get("/feedback", headers=learner).status_code == 403
    assert client.put(f"/feedback/{id_}", json={"handled": True}, headers=learner).status_code == 403
    assert client.delete(f"/feedback/{id_}", headers=learner).status_code == 403


def test_bad_remarks_are_refused(gallery_course):
    _, learner = sign_in("leo")
    course = gallery_course["course"]
    assert [leave(course, learner, **c) for c in ({"text": "  "}, {"text": "x" * 1001}, {"step": 99}, {"step": 0}, {"reason": "x"})] == [422] * 5
    assert leave("f" * 32, learner) == 404
    assert client.put("/feedback/unknown", json={"handled": True}, headers=gallery_course["headers"]).status_code == 404


def test_a_draft_takes_no_remark_from_others(ana):  # noqa: F811
    assert leave(ana["course"], sign_in("leo")[1]) == 404


def test_only_the_landscapes_take_remarks(gallery_course):
    course = storage.get_course(gallery_course["course"])
    storage.save_course(course.model_copy(update={"collection": "tropical"}))
    assert leave(course.id, sign_in("leo")[1]) == 409


def test_too_many_waiting_remarks_are_stopped(gallery_course, monkeypatch):
    monkeypatch.setattr(feedback, "MAX_WAITING", 2)
    _, learner = sign_in("leo")
    assert [leave(gallery_course["course"], learner) for _ in range(3)] == [204, 204, 429]


def test_deleting_an_account_erases_its_remarks(gallery_course):
    _, learner = sign_in("leo")
    _, other = sign_in("mia")
    leave(gallery_course["course"], learner)
    leave(gallery_course["course"], other, text="Reste")
    assert client.delete("/account", headers=learner).status_code == 204
    assert [r["text"] for r in client.get("/feedback", headers=gallery_course["headers"]).json()] == ["Reste"]
