"""The PDF button on the site: Streamlit runs its function in another thread, without the visitor's session."""

from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import httpx
import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.test_accounts import ana, client, public, sign_in  # noqa: F401
from tests.test_gallery import publish, tutorial  # noqa: F401


def test_a_learner_downloads_the_pdf(tutorial, monkeypatch):  # noqa: F811
    assert publish(tutorial).status_code == 200
    learner, _ = sign_in("leo")
    course = client.get(f"/courses/{tutorial['course']}", headers={"X-Account-Id": learner["id"]}).json()

    def answer(method, url, headers=None, timeout=None, **kwargs):
        path = str(url).split("/", 3)[3]
        r = client.request(method, f"/{path}", headers=headers, **kwargs)
        r.request = httpx.Request(method, url)
        return r

    buttons = []
    monkeypatch.setattr(httpx, "request", answer)
    monkeypatch.setattr(httpx, "get", lambda url, **kw: answer("GET", url, **kw))
    monkeypatch.setattr(st, "user", SimpleNamespace(is_logged_in=True))
    monkeypatch.setattr(st, "download_button", lambda *a, data, **kw: buttons.append(data))
    st.cache_data.clear()
    page = AppTest.from_file("../frontend/app.py", default_timeout=60)
    for key, value in {"account": learner, "page": "course", "course_id": course["id"], "step": 1,
                       "artwork": {"id": course["artwork_id"]}, "materials": course["materials"]}.items():
        page.session_state[key] = value
    page.run()
    st.cache_data.clear()
    assert not page.exception and not page.error
    with ThreadPoolExecutor(1) as other_thread:
        assert other_thread.submit(buttons[0]).result().startswith(b"%PDF")
