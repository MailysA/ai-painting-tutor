import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.main import app

LINK = "https://www.amazon.fr/dp/B000000000?tag=exemple-21"


@pytest.fixture
def client():
    return TestClient(app, headers={"Authorization": "Bearer test-api-token"})


def urls(response):
    return {s["id"]: s["url"] for s in response.json() if s["url"]}


def test_links_are_kept_changed_and_removed(client):
    first = client.get("/supplies").json()
    assert not any(s["url"] for s in first) and {"paint_set", "flat", "masking_tape", "primary_red"} <= {s["id"] for s in first}
    assert len({s["id"] for s in first}) == len(first)
    assert urls(client.put("/supplies", json={"links": {"flat": f" {LINK} ", "palette": ""}})) == {"flat": LINK}
    assert urls(client.get("/supplies")) == {"flat": LINK}
    assert urls(client.put("/supplies", json={"links": {"flat": ""}})) == {}


@pytest.mark.parametrize("links", [{"flat": "javascript:alert(1)"}, {"flat": "http://amazon.fr/x"}, {"flat": "amazon.fr"},
                                   {"flat": "https://"}, {"flat": "https://amazon.fr/a b"}, {"unknown": LINK}])
def test_bad_links_are_refused_and_change_nothing(client, links):
    client.put("/supplies", json={"links": {"flat": LINK}})
    assert client.put("/supplies", json={"links": links}).status_code == 422
    assert urls(client.get("/supplies")) == {"flat": LINK}


def test_only_the_administrator_sees_them(client, monkeypatch):
    monkeypatch.setenv("APP_MODE", "public")
    get_settings.cache_clear()
    def headers(email):
        return {"X-Account-Id": client.post("/account", json={"issuer": "https://accounts.example", "subject": email, "email": email, "email_verified": True, "name": "A"}).json()["id"]}
    learner, admin = headers("learner@example.org"), headers("ana@example.org")
    assert client.get("/supplies").status_code == 401
    assert client.get("/supplies", headers=learner).status_code == 403
    assert client.put("/supplies", json={"links": {}}, headers=learner).status_code == 403
    assert client.get("/supplies", headers=admin).status_code == 200
