"""The page a signed-in learner opens first, with the API replaced by a few fixed answers."""

import io
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
import streamlit as st
from PIL import Image
from streamlit.testing.v1 import AppTest

from backend.services import knowledge

ACCOUNT = {"id": "a1", "name": "Ana", "email": "ana@example.org", "is_admin": False, "plan": "free", "pigment_ids": []}
STARTED = [{"id": f"c{i}", "status": "done", "owner": None, "artwork_id": "x", "published": {"title": f"Started {i}"}} for i in range(3)]
CARD = {"id": "g1", "title": "Wheat", "artist": "Van Gogh", "date": "1889", "kind": "fields", "level": "beginner", "language": "en",
        "difficulty": 2, "steps": 11, "free": True, "locked": False,
        "url": "https://www.metmuseum.org/art/collection/search/436535"}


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
    coming = next(h.proto.body for h in page.get("html") if '<section class="coming">' in h.proto.body)
    listed = json.loads(Path("frontend/static/coming/cards.json").read_text("utf-8"))
    assert coming.count("<li>") == len(listed) - 1 and "436535" not in coming  # the one with a tutorial is not repeated
    assert all(Path(f"frontend/static/coming/{p['bank_id']}.jpg").exists() for p in listed)


def test_no_price_is_shown_while_no_paid_offer_is_open(monkeypatch):
    offers = [{"id": "free", "price_eur_month": 0, "full_gallery": False, "available": True},
              {"id": "studio", "price_eur_month": 9, "full_gallery": True, "available": False}]
    answers = {"/health": {"app_mode": "public", "llm_provider": "mock"}, "/plans": offers, "/catalogue": [],
               "/knowledge/pigments": [p.model_dump() for p in knowledge.pigments().values()], "/knowledge/brushes": [b.model_dump() for b in knowledge.brushes().values()]}
    monkeypatch.setattr(httpx, "request", lambda method, url, **kw: httpx.Response(200, json=answers[httpx.URL(url).path], request=httpx.Request(method, url)))
    st.cache_data.clear()
    page = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
    st.cache_data.clear()
    assert not page.exception and not page.error
    assert "€" not in "".join(str(h.proto) for h in page.get("html"))
    assert [b.key for b in page.button] == ["sign_in_top", "sign_in_bottom"]
