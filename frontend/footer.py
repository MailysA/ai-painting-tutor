"""Bottom of every page: contact, sources and what happens to the learner's data."""

from __future__ import annotations

import html
import re
from collections.abc import Callable

import streamlit as st

# (link, text key): everything the app is really built with.
SOURCES = [("https://inversepainting.github.io/", "foot_src_model"), ("https://en.wikipedia.org/wiki/Kubelka%E2%80%93Munk_theory", "foot_src_colour"),
           ("https://www.metmuseum.org/about-the-met/policies-and-documents/open-access", "foot_src_bank"), ("https://fonts.google.com/specimen/Bricolage+Grotesque", "foot_src_fonts")]
AUTHOR, AUTHOR_PAGE = "Maïlys Airouche", "https://substack.com/@mailysairouche"
AI_NAMES = {"openai": "OpenAI", "claude": "Anthropic"}

CSS = """
<style>
  /* One quiet line; the details open on demand. */
  .st-key-footer { margin: 4.5rem 0 -3rem; padding-top: 1rem; border-top: 1px solid #EDE3D1; }
  .st-key-footer .name { font-size: .85rem; color: #6B6C82; margin: 0; }
  .st-key-footer button, .st-key-footer button p { font-size: .85rem; color: #55566F; min-height: 0; }
  .st-key-footer button { padding-top: .2rem; padding-bottom: .2rem; }
  .st-key-footer button:hover p { color: #2236B0; }
  .foot { max-width: 24rem; }
  .foot p, .foot li { font-size: .88rem; line-height: 1.5; color: #17193A; margin: 0 0 .6rem; }
  .foot ul { list-style: none; margin: 0; padding: 0; }
  .foot a { color: #2236B0; }
</style>
"""


def _details(title: str, body: str) -> None:
    with st.popover(title, type="tertiary"):
        st.html(f'<div class="foot">{body}</div>')


def contact_html(t: Callable[..., str], email: str, publisher: str, host: str) -> str:
    """Only what is filled in (.env); an address that does not look like one is never turned into a link."""
    rows = []
    if re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", email):
        rows.append(f'{html.escape(t("foot_write"))} <a href="mailto:{email}">{email}</a>')
    if publisher:
        rows.append(html.escape(t("foot_publisher", name=publisher)))
    if host:
        rows.append(html.escape(t("foot_host", name=host)))
    return "".join(f"<p>{r}</p>" for r in rows)


def render(t: Callable[..., str], public: bool, llm: str, email: str, publisher: str, host: str) -> None:
    st.html(CSS)
    ai = AI_NAMES.get(llm)
    sent = t("foot_sent", ai=ai) if ai else t("foot_sent_model")
    data = [t("foot_kept_public"), t("foot_no_ai"), t("foot_cookies"), t("foot_delete")] if public else [t("foot_kept_local"), sent]
    with st.container(key="footer", horizontal=True, vertical_alignment="center", gap="medium"):
        st.html('<p class="name">AI Painting Tutor</p>', width="content")
        _details(t("foot_about"), f'<p>{html.escape(t("foot_author", name=AUTHOR))}</p><p><a href="{AUTHOR_PAGE}" target="_blank" rel="noopener">{html.escape(t("foot_substack"))}</a></p>')
        if contact := contact_html(t, email, publisher, host):
            _details(t("foot_contact"), contact)
        _details(t("foot_sources"), "<ul>" + "".join(
            f'<li><a href="{url}" target="_blank" rel="noopener">{html.escape(t(key + "_name"))}</a> {html.escape(t(key))}</li>' for url, key in SOURCES) + "</ul>")
        _details(t("foot_data"), "".join(f"<p>{html.escape(r)}</p>" for r in [*data, t("foot_limits")])
                 + "".join(f'<p><a href="{path}" target="_blank">{html.escape(t(key))}</a></p>'
                            for path, key in (("/confidentialite", "foot_privacy"), ("/conditions", "foot_terms")) if public))
