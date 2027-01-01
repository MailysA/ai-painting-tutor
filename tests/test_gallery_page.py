"""The page a signed-in learner opens first, with the API replaced by a few fixed answers."""

import ast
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
from frontend import i18n

ACCOUNT = {"id": "a1", "name": "Ana", "email": "ana@example.org", "is_admin": False, "plan": "free", "pigment_ids": []}
STARTED = [{"id": f"c{i}", "status": "done", "owner": None, "artwork_id": "x", "published": {"title": f"Started {i}"}} for i in range(3)]
CARD = {"id": "g1", "painting": "met-436535", "title": "Wheat", "artist": "Van Gogh", "date": "1889", "kind": "fields", "language": "en",
        "steps": 11, "free": True, "locked": False,
        "url": "https://www.metmuseum.org/art/collection/search/436535"}

PREVIEW = {"steps": [{"number": 1, "title": "The <b>sky</b>", "picture": "data:image/jpeg;base64,"}], "colours": 4, "brushes": ["Flat brush"], "width_cm": 15, "height_cm": 20}
SENT = {"remarks": [{"course_title": "Wheat", "step": 3, "text": "Where <b>is</b> it?", "at": "2026-12-28T10:00:00Z", "handled": True}],
        "reviews": [{"course_title": "Lake", "rating": 5, "text": "So proud", "at": "2026-12-30T10:00:00Z", "public": True}]}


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
        body = {"/health": {"app_mode": "public", "llm_provider": "mock"}, "/courses": STARTED, "/catalogue": [CARD], "/plans": [], "/account/feedback": SENT,
                "/favourites": ["met-10149"], "/catalogue/g1/preview": PREVIEW}[path]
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
    coming = [h.proto.body for h in page.get("html") if 'class="soon-card' in h.proto.body]
    listed = json.loads(Path("frontend/static/coming/cards.json").read_text("utf-8"))
    drawn = sum(len(cards) for cards in json.loads(Path("frontend/static/collections/cards.json").read_text("utf-8")).values())
    assert len(coming) == len(listed) - 1 + drawn and not any("436535" in x for x in coming)  # the one with a tutorial is not repeated
    assert all(Path(f"frontend/static/coming/{p['bank_id']}.jpg").exists() for p in listed)
    hearts = [b.key for b in page.button if (b.key or "").startswith("fav_")]
    assert len(hearts) == len(coming) + 1 and [k for k in hearts if k.startswith("fav_on_")] == ["fav_on_soon_gallery_met-10149"]


def test_the_two_kinds_of_painting_are_never_mixed(asked):
    page = AppTest.from_file("../frontend/app.py", default_timeout=30)
    page.session_state["account"] = ACCOUNT
    page.run()
    upright = ["upright" in h.proto.body for h in page.get("html") if 'class="soon-card' in h.proto.body]
    assert all('class="lock"' in h.proto.body for h in page.get("html") if 'class="soon-card' in h.proto.body)
    assert upright == sorted(upright) and len(set(upright)) == 2  # every landscape, then every easy painting
    assert [h.value for h in page.subheader] == [i18n.t(k, page.session_state["lang"]) for k in ("coming_masters", "coming_easy")]


def test_the_steps_are_shown_before_anything_is_started(asked):
    page = AppTest.from_file("../frontend/app.py", default_timeout=30)
    page.session_state["account"] = ACCOUNT
    page.run().button(key="choose_g1").click().run()
    assert not page.exception and not page.error and page.session_state["page"] == "home"
    assert "/catalogue/g1/preview" in asked and not any("progress" in p for p in asked)
    assert any("The &lt;b&gt;sky&lt;/b&gt;" in h.proto.body for h in page.get("html"))


def test_the_account_keeps_what_the_learner_wrote(asked):
    page = AppTest.from_file("../frontend/app.py", default_timeout=30)
    page.session_state["account"], page.session_state["page"] = ACCOUNT, "account"
    page.run()
    assert not page.exception and not page.error
    assert [x.value for x in page.text] == ["So proud", "Where <b>is</b> it?"]  # the latest first, never as formatting


def test_no_price_is_shown_while_no_paid_offer_is_open(monkeypatch):
    offers = [{"id": "free", "price_eur_month": 0, "full_gallery": False, "available": True},
              {"id": "studio", "price_eur_month": 9, "full_gallery": True, "available": False}]
    answers = {"/health": {"app_mode": "public", "llm_provider": "mock"}, "/plans": offers, "/catalogue": [], "/reviews/public": [],
               "/knowledge/pigments": [p.model_dump() for p in knowledge.pigments().values()], "/knowledge/brushes": [b.model_dump() for b in knowledge.brushes().values()]}
    monkeypatch.setattr(httpx, "request", lambda method, url, **kw: httpx.Response(200, json=answers[httpx.URL(url).path], request=httpx.Request(method, url)))
    st.cache_data.clear()
    page = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
    st.cache_data.clear()
    assert not page.exception and not page.error
    assert "€" not in "".join(str(h.proto) for h in page.get("html"))
    assert [b.key for b in page.button] == ["sign_in_top", "sign_in_bottom"]


def test_the_review_and_the_photo_are_one_click_away_before_every_step_is_ticked(asked, monkeypatch):
    done, plain = [], httpx.request
    course = {"id": "g1", "steps": [{"number": 1}, {"number": 2}], "published": {"title": "Wheat"}, "status": "done", "owner": None, "artwork_id": "x"}

    def answer(method, url, **kwargs):
        path = httpx.URL(url).path
        if path == "/courses/g1/progress" and method == "PUT":
            done[:] = kwargs["json"]["completed_steps"]
        body = {"/courses/g1": course, "/courses/g1/progress": {"completed_steps": done, "current_step": 1, "started": True}, "/courses/g1/review": None}
        return httpx.Response(200, json=body[path], request=httpx.Request(method, url)) if path in body else plain(method, url, **kwargs)

    monkeypatch.setattr(httpx, "request", answer)
    page = AppTest.from_file("../frontend/app.py", default_timeout=30)
    for key, value in {"account": ACCOUNT, "page": "review", "course_id": "g1", "artwork": {"id": "x"}}.items():
        page.session_state[key] = value
    page.run()
    assert not page.exception and not page.error and not page.get("file_uploader")
    page.button(key="review_finish").click().run()
    assert not page.exception and done == [1, 2] and len(page.get("file_uploader")) == 1
    assert not any("None" in m.value for m in page.markdown)


def test_the_public_page_opens_with_the_old_masters_then_the_easy_collections(monkeypatch):
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "olive").save(buf, format="JPEG")
    answers = {"/health": {"app_mode": "public", "llm_provider": "mock"}, "/plans": [{"id": "free", "price_eur_month": 0, "full_gallery": False, "available": True}], "/catalogue": [CARD, *({**CARD, "id": f"m{i}", "painting": f"met-{i}", "title": f"Lake {i}"} for i in range(5))], "/reviews/public": [],
               "/knowledge/pigments": [p.model_dump() for p in knowledge.pigments().values()], "/knowledge/brushes": [b.model_dump() for b in knowledge.brushes().values()]}

    def answer(method, url, **kw):
        path, request = httpx.URL(url).path, httpx.Request(method, url)
        return httpx.Response(200, content=buf.getvalue(), request=request) if path.endswith("/image") else httpx.Response(200, json=answers[path], request=request)

    monkeypatch.setattr(httpx, "request", answer)
    monkeypatch.setattr(httpx, "get", lambda url, **kw: answer("GET", url, **kw))
    st.cache_data.clear()
    page = AppTest.from_file("../frontend/app.py", default_timeout=30).run()
    st.cache_data.clear()
    assert not page.exception and not page.error
    shown = "".join(h.proto.body for h in page.get("html"))
    lang = page.session_state["lang"]
    places = [shown.index(x) for x in (i18n.t("land_masters_title", lang), "Lake 0", "Lake 2", i18n.t("land_collections_title", lang))]
    assert places == sorted(places)
    assert "Lake 3" not in shown and "Wheat" not in shown and 'class="soon-card' not in shown  # an overview: the rest after signing in
    assert i18n.t("land_see_all", lang, n=6) in [b.label for b in page.button]


def test_signing_in_from_a_painting_opens_it_when_the_public_page_is_previewed(monkeypatch):
    """The preview (?vitrine=1) stops the script early: what the button needs must already be defined."""
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "olive").save(buf, format="JPEG")
    course = {"id": "g1", "status": "failed", "status_message": "stopped", "owner": None, "artwork_id": "x", "materials": {}, "published": {"title": "Wheat"}}
    answers = {"/health": {"app_mode": "local", "llm_provider": "mock"}, "/plans": [{"id": "free", "price_eur_month": 0, "full_gallery": False, "available": True}], "/catalogue": [CARD], "/reviews/public": [],
               "/catalogue/g1/preview": PREVIEW, "/courses": [], "/courses/g1": course, "/courses/g1/progress": {"completed_steps": [], "current_step": 1, "started": False}, "/feedback": [], "/reviews": [],
               "/knowledge/pigments": [p.model_dump() for p in knowledge.pigments().values()], "/knowledge/brushes": [b.model_dump() for b in knowledge.brushes().values()]}

    def answer(method, url, **kw):
        path, request = httpx.URL(url).path, httpx.Request(method, url)
        return httpx.Response(200, content=buf.getvalue(), request=request) if path.endswith("/image") else httpx.Response(200, json=answers[path], request=request)

    monkeypatch.setattr(httpx, "request", answer)
    monkeypatch.setattr(httpx, "get", lambda url, **kw: answer("GET", url, **kw))
    st.cache_data.clear()
    page = AppTest.from_file("../frontend/app.py", default_timeout=30)
    page.query_params["vitrine"] = "1"
    page.run().button(key="choose_g1").click().run()
    page.button(key="peek_sign_in").click().run()
    st.cache_data.clear()
    assert not page.exception
    assert page.session_state["page"] == "course" and page.session_state["course_id"] == "g1"


def test_opening_a_painting_writes_nothing_else_on_the_page(asked):
    page = AppTest.from_file("../frontend/app.py", default_timeout=30)
    page.session_state["account"] = ACCOUNT
    page.run()
    page.button(key="choose_g1").click().run()
    assert not page.exception and not [x for x in (*page.markdown, *page.code, *page.text) if "None" in x.value]
    bare = [n.lineno for n in ast.walk(ast.parse(Path("frontend/app.py").read_text("utf-8"))) if isinstance(n, ast.Expr) and not isinstance(n.value, (ast.Call, ast.Constant))]
    assert bare == []  # Streamlit would write their value


def test_the_overview_lists_only_what_the_painting_uses(monkeypatch):
    """One tube, one brush: the pencil drawing asks for no brush and the unused mix for no tube."""
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "olive").save(buf, format="JPEG")

    def mix(*ids):
        return {"components": [{"pigment_id": i, "name": f"<{i}>", "parts": 1, "display_hex": "#112233"} for i in ids]}

    def step(n, **more):
        return {"number": n, "title": f"Step {n}", "stage_image": None, "stage_position": n, "brush_id": "flat", "brush_name": "Flat brush", "tools": [], "color_keys": [], **more}

    course = {"id": "g1", "status": "done", "owner": None, "artwork_id": "x", "published": CARD, "generated_by": {}, "tracing": "t.png", "palette_mixes": {"a": mix("black"), "b": mix("primary_red")},
              "materials": {"language": "en", "canvas_width_cm": 15.0, "canvas_height_cm": 20.0, "pigment_ids": ["primary_red", "black"]},
              "analysis": {**dict.fromkeys(("composition", "background", "middle_ground", "foreground", "lighting", "shadows", "color_relationships"), ""), "painting_order": [], "techniques": [], "dominant_colors": []},
              "steps": [step(1, stage_position=-1, brush_id="detail", brush_name="Detail brush"), step(2, tools=["sponge"], color_keys=["a"])]}
    answers = {"/health": {"app_mode": "public", "llm_provider": "mock"}, "/courses": [], "/catalogue": [CARD], "/plans": [], "/courses/g1": course, "/feedback": [], "/reviews": [], "/favourites": [],
               "/courses/g1/progress": {"completed_steps": [], "current_step": 1, "started": False}}

    def answer(method, url, **kw):
        path, request = httpx.URL(url).path, httpx.Request(method, url)
        return httpx.Response(200, content=buf.getvalue(), request=request) if path.endswith(("/image", "/original")) else httpx.Response(200, json=answers[path], request=request)

    monkeypatch.setattr(httpx, "request", answer)
    monkeypatch.setattr(httpx, "get", lambda url, **kw: answer("GET", url, **kw))
    monkeypatch.setattr(st, "user", SimpleNamespace(is_logged_in=True))
    st.cache_data.clear()
    page = AppTest.from_file("../frontend/app.py", default_timeout=30)
    for key, value in {"account": ACCOUNT, "page": "course", "course_id": "g1", "artwork": {"id": "x"}, "lang": "en"}.items():
        page.session_state[key] = value
    page.run()
    st.cache_data.clear()
    needs = next(h.proto.body for h in page.get("html") if 'class="card needs"' in h.proto.body)
    assert all(x in needs for x in ("15 × 20 cm", "&lt;black&gt;", "Flat brush", "Sponge", "Pencil", "model to trace"))
    assert "primary_red" not in needs and "Detail brush" not in needs


@pytest.mark.parametrize("cookie, step", [("g1.2", 2), ("g1.99", 1), ("g1.x", 1), ("autre.2", None), ("g1", 1)])
def test_a_page_that_was_paused_opens_again_at_the_same_step(asked, monkeypatch, cookie, step):
    from streamlit.runtime.context import ContextProxy
    monkeypatch.setattr(ContextProxy, "cookies", property(lambda self: {"reprise": cookie}))
    before = httpx.request
    course = {"id": "g1", "artwork_id": "x", "materials": {}, "steps": [{}, {}, {}]}

    def answer(method, url, **kw):
        path = httpx.URL(url).path
        if path in ("/courses/g1", "/courses/g1/progress"):
            return httpx.Response(200, json=course if path.endswith("g1") else {"current_step": 1, "completed_steps": []}, request=httpx.Request(method, url))
        return before(method, url, **kw)

    monkeypatch.setattr(httpx, "request", answer)
    page = AppTest.from_file("../frontend/app.py", default_timeout=30)
    page.session_state["account"] = ACCOUNT
    page.run()  # the page of this shortened tutorial itself is not tested here
    opened = page.session_state["course_id"]
    assert (opened, page.session_state["step"]) == ("g1", step) if step else not opened
