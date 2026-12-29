"""The page a signed-in learner opens first, with the API replaced by a few fixed answers."""

import io
from types import SimpleNamespace

import httpx
import pytest
import streamlit as st
from PIL import Image
from streamlit.testing.v1 import AppTest

ACCOUNT = {"id": "a1", "name": "Ana", "email": "ana@example.org", "is_admin": False, "plan": "free", "pigment_ids": []}
STARTED = [{"id": f"c{i}", "status": "done", "owner": None, "artwork_id": "x", "published": {"title": f"Started {i}"}} for i in range(3)]
CARD = {"id": "g1", "title": "Wheat", "artist": "Van Gogh", "date": "1889", "kind": "fields", "level": "beginner", "language": "en",
        "difficulty": 2, "steps": 11, "free": True, "locked": False}


@pytest.fixture
def asked(monkeypatch):
    calls, buf = [], io.BytesIO()
    Image.new("RGB", (40, 30), "olive").save(buf, format="JPEG")

    def answer(method, url, **kwargs):
        path = httpx.URL(url).path
        calls.append(path)
        request = httpx.Request(method, url)
        if path.endswith(("/image", "/original")):
            return httpx.Response(200, content=buf.getvalue(), request=request)
        body = {"/health": {"app_mode": "public", "llm_provider": "mock"}, "/courses": STARTED, "/catalogue": [CARD]}[path]
        return httpx.Response(200, json=body, request=request)

    monkeypatch.setattr(httpx, "request", answer)
    monkeypatch.setattr(httpx, "get", lambda url, **kw: answer("GET", url, **kw))
    monkeypatch.setattr(st, "user", SimpleNamespace(is_logged_in=True))
    st.cache_data.clear()
    yield calls
    st.cache_data.clear()


def test_the_gallery_never_waits_for_the_history(asked):
    page = AppTest.from_file("../frontend/app.py", default_timeout=30)
    page.session_state["account"] = ACCOUNT
    page.run()
    assert not page.exception and not page.error
    pictures = [p for p in asked if p.endswith(("/image", "/original"))]
    assert pictures == ["/catalogue/g1/image", "/courses/c0/original", "/courses/c1/original", "/courses/c2/original"]
    assert [b.label for b in page.sidebar.button if b.label.startswith("Started")] == ["Started 0", "Started 1", "Started 2"]
    assert not any("None" in m.value for m in page.markdown)
