"""The guard in front of the site (frontend/server.py)."""

import asyncio
import json
from types import SimpleNamespace

import httpx
import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from frontend import server


async def site(scope, receive, send):
    if scope["type"] == "websocket":
        await receive()
        await send({"type": "websocket.accept"})
        await receive()
        return
    await send({"type": "http.response.start", "status": 200, "headers": [(b"x-frame-options", b"ALLOWALL")]})
    await send({"type": "http.response.body", "body": b"ok"})


def _runtime(monkeypatch, files=None, **sessions):
    infos = {k: SimpleNamespace(session=SimpleNamespace(_user_info=v)) for k, v in sessions.items()}
    fake = SimpleNamespace(_session_mgr=SimpleNamespace(get_active_session_info=infos.get), uploaded_file_mgr=SimpleNamespace(file_storage=files or {}))
    monkeypatch.setattr(server.runtime, "get_instance", lambda: fake)


def test_headers_are_on_every_answer_and_figures_are_hidden():
    web = TestClient(server.Guard(site))
    r = web.get("/")
    assert r.status_code == 200 and r.headers.get_list("x-frame-options") == ["SAMEORIGIN"]
    assert "frame-ancestors 'self'" in r.headers["content-security-policy"] and r.headers["x-content-type-options"] == "nosniff"
    assert web.get("/_stcore/metrics").status_code == web.get("/_stcore/metrics/").status_code == 404


def test_only_signed_in_people_send_files_and_only_a_few(monkeypatch):
    monkeypatch.setattr(server, "ONLINE", True)
    web, one = TestClient(server.Guard(site)), SimpleNamespace(data=b"x" * 100)
    _runtime(monkeypatch, {"full": {str(i): one for i in range(server.MAX_KEPT)}}, visitor={}, ana={"is_logged_in": True}, full={"is_logged_in": True})

    def send(session):
        return web.put(f"/_stcore/upload_file/{session}/f", content=b"x").status_code

    assert [send(s) for s in ("visitor", "unknown", "ana", "full")] == [403, 400, 200, 429]
    monkeypatch.setattr(server, "MAX_KEPT_ALL", 200)
    assert send("ana") == 429
    monkeypatch.setattr(server, "ONLINE", False)
    monkeypatch.setattr(server, "MAX_KEPT_ALL", 10_000)
    assert send("visitor") == 200  # on one's own computer, without accounts


def test_one_address_cannot_take_every_place(monkeypatch):
    monkeypatch.setattr(server, "MAX_TABS", 1)
    guard = server.Guard(site)
    web = TestClient(guard)
    with web.websocket_connect("/_stcore/stream"):
        with pytest.raises(WebSocketDisconnect):
            with web.websocket_connect("/_stcore/stream"):
                pass
    with web.websocket_connect("/_stcore/stream"):
        pass
    assert not guard.tabs


def test_the_address_cannot_be_invented(monkeypatch):
    scope = {"headers": [(b"x-forwarded-for", b"1.1.1.1, 9.9.9.9")], "client": ("10.0.0.1", 1)}
    assert server.address(scope) == "10.0.0.1"
    monkeypatch.setattr(server, "ONLINE", True)
    assert server.address(scope) == "9.9.9.9"


def test_streamlit_still_has_what_the_guard_reads():
    """These are internal names of Streamlit: an update that renames them must be noticed here, not online."""
    from streamlit.runtime.app_session import AppSession
    from streamlit.runtime.memory_uploaded_file_manager import MemoryUploadedFileManager
    from streamlit.runtime.runtime import Runtime
    from streamlit.runtime.websocket_session_manager import WebsocketSessionManager

    assert hasattr(WebsocketSessionManager, "get_active_session_info") and hasattr(MemoryUploadedFileManager("/x"), "file_storage")
    assert "_user_info" in AppSession.__init__.__code__.co_names and "_session_mgr" in Runtime.__init__.__code__.co_names
    assert hasattr(Runtime, "uploaded_file_mgr") and asyncio.iscoroutinefunction(server.Guard.__call__)


@pytest.fixture
def counted(monkeypatch):
    """Online, with an API that records the seconds it receives."""
    calls = SimpleNamespace(seconds=[], open=True)

    def answer(request):
        calls.seconds.append(json.loads(request.content)["seconds"])
        return httpx.Response(200, json={"open": calls.open}) if calls.open is not None else httpx.Response(500)

    real = httpx.AsyncClient
    monkeypatch.setattr(server.httpx, "AsyncClient", lambda **k: real(transport=httpx.MockTransport(answer)))
    for name, value in {"API_URL": "http://api", "API_ACCESS_TOKEN": "x"}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("STARTED_AT", raising=False)
    monkeypatch.setattr(server, "ONLINE", True)
    return calls


def test_past_the_limit_visitors_get_the_closed_page(counted, monkeypatch):
    counted.open = False
    web = TestClient(server.Guard(site))
    r = web.get("/")
    assert r.status_code == 503 and "rouvre le 1er" in r.text and r.headers["x-frame-options"] == "SAMEORIGIN"
    assert web.get("/_stcore/health").status_code == 200
    with pytest.raises(WebSocketDisconnect):
        with web.websocket_connect("/_stcore/stream"):
            pass
    assert len(counted.seconds) == 1  # not asked again at every visit
    counted.open = True
    monkeypatch.setattr(server, "ASK_AGAIN_S", 0)
    assert web.get("/").status_code == 200  # the 1st of the month


def test_a_failure_of_the_count_keeps_the_site_open_and_the_time(counted):
    async def go():
        meter = server.Meter()
        meter.waiting, counted.open = 100.0, None
        assert await meter.update() and meter.waiting >= 100
        counted.open = True
        assert await meter.update() and meter.waiting < 1
    asyncio.run(go())


def test_time_that_overlaps_is_counted_once(counted, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(server.time, "monotonic", lambda: clock[0])
    meter = server.Meter()
    for act, wait in ((meter.enter, 10), (meter.enter, 10), (meter.leave, 10), (meter.leave, 500), (meter.enter, 5), (meter.leave, 0)):
        act()
        clock[0] += wait
    assert meter.waiting == 35


def _hung_up(web):
    with web.websocket_connect("/_stcore/stream") as line:
        with pytest.raises(WebSocketDisconnect) as closed:
            line.receive_text()
    return closed.value.code


def test_a_silent_line_is_closed_and_so_is_everyone_at_the_limit(counted, monkeypatch):
    monkeypatch.setattr(server, "LOOK_S", 0.02)
    monkeypatch.setattr(server, "IDLE_S", 0.1)
    assert _hung_up(TestClient(server.Guard(site))) == 1001
    monkeypatch.setattr(server, "IDLE_S", 60)
    monkeypatch.setattr(server, "COUNT_EVERY_S", 0)
    guard = server.Guard(site)
    web = TestClient(guard)
    web.get("/")
    monkeypatch.setattr(server, "COUNT_EVERY_S", 0.05)
    with web.websocket_connect("/_stcore/stream") as line:
        counted.open = False
        with pytest.raises(WebSocketDisconnect):
            line.receive_text()
    assert guard.meter.busy == 0


def test_the_hours_of_the_month(monkeypatch):
    from backend.config import get_settings
    from backend.main import app
    api = TestClient(app, headers={"Authorization": "Bearer test-api-token"})

    def add(seconds):
        return api.post("/opening", json={"seconds": seconds}).json()

    assert add(7200) == {"open": True, "hours": 2.0, "limit": 0}
    monkeypatch.setenv("MONTHLY_HOURS_LIMIT", "3")
    get_settings.cache_clear()
    assert add(0)["open"] and add(3000)["open"] and not add(600)["open"] and not add(0)["open"]
    assert TestClient(app).post("/opening", json={"seconds": 1}).status_code == 401
    assert api.post("/opening", json={"seconds": -5}).status_code == 422


@pytest.mark.parametrize("french, english, title", [("/confidentialite", "/privacy", "Politique de confidentialité"), ("/conditions", "/terms", "Conditions d’utilisation")])
def test_the_legal_pages_have_their_address_even_when_the_site_is_closed(monkeypatch, french, english, title):
    monkeypatch.setattr(server, "ONLINE", True)

    async def closed(self):
        return False

    monkeypatch.setattr(server.Meter, "update", closed)
    monkeypatch.setenv("CONTACT_EMAIL", "bonjour@example.org")
    web = TestClient(server.Guard(site))
    assert web.get("/").status_code == 503
    for path in (french, english + "/"):
        r = web.get(path)
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/html") and f"<h1>{title}</h1>" in r.text
        assert r.text.count("mailto:bonjour@example.org") == 2 and not any(x in r.text for x in ("{contact", "{title", "{content"))
    monkeypatch.setenv("CONTACT_EMAIL", "<script>")
    assert "mailto:" not in (page := web.get(english).text) and "{contact" not in page and "<script>" not in page


def test_visitors_of_the_old_address_are_sent_to_the_site(monkeypatch):
    monkeypatch.setattr(server, "ONLINE", True)
    monkeypatch.setattr(server, "SITE", "https://www.example.org")

    async def open_(self):
        return True

    monkeypatch.setattr(server.Meter, "update", open_)
    old = TestClient(server.Guard(site), base_url="https://old.run.app", follow_redirects=False)
    r = old.get("/conditions?a=1")
    assert r.status_code == 307 and r.headers["location"] == "https://www.example.org/conditions?a=1"
    assert old.get("/_stcore/health").status_code == 200
    assert TestClient(server.Guard(site), base_url="https://www.example.org", follow_redirects=False).get("/").status_code == 200
