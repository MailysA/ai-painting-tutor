"""The guard in front of the site (frontend/server.py)."""

import asyncio
from types import SimpleNamespace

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
