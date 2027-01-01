"""AI Painting Tutor — Streamlit frontend. Talks to the FastAPI backend only."""

from __future__ import annotations

import base64
import html
import io
import json
import math
import os
import time
from collections import Counter
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import httpx
import streamlit as st
from dotenv import dotenv_values
from PIL import Image, ImageDraw, ImageFont, ImageOps

from brush_shapes import brush_svg
import footer
import landing
from i18n import LANGS, STRINGS, brush_name, brush_shape, museum_date, pigment_name, t as _t
from paint_loader import drips_scene, mixes_scene, paint_scene, touch_script

API_URL = os.environ.get("API_URL", "http://localhost:8000")
API_ACCESS_TOKEN = os.environ.get("API_ACCESS_TOKEN") or dotenv_values(".env").get("API_ACCESS_TOKEN", "")
CONTACT = [os.environ.get(k) or dotenv_values(".env").get(k) or "" for k in ("CONTACT_EMAIL", "PUBLISHER_NAME", "HOST_NAME")]
API_HEADERS = {"Authorization": f"Bearer {API_ACCESS_TOKEN}"} if API_ACCESS_TOKEN else {}

st.set_page_config(page_title="AI Painting Tutor", page_icon="🎨", layout="wide", initial_sidebar_state=210)

# Colours, fonts and widgets come from .streamlit/config.toml (locked light theme).
# This CSS styles our own HTML snippets (paint dabs, cards, pills) and a few containers by key.
INK, MUTED = "#17193A", "#55566F"

st.html(
    """
<style>
  /* The paint runs from the very top of the window, edge to edge. */
  .stAppHeader { background: transparent; }
  .stAppHeader button { background: #FFFFFF; color: #17193A; box-shadow: 0 2px 8px rgba(16,25,79,.3); }
  .stMainBlockContainer { padding: 0 clamp(1.2rem, 5vw, 5rem) 5rem; max-width: 1500px; }
  .st-key-drips_home, .st-key-drips_page { margin: 0 calc(50% - 50cqw); width: 100cqw !important; max-width: none; }
  .st-key-drips_home *, .st-key-drips_page * { width: 100% !important; max-width: none; }
  .stMain { container-type: inline-size; }
  /* The paint runs over the page and lets clicks through; the content below starts as if it were shorter
     (margins = visible band - height given in drips()). */
  .st-key-drips_home, .st-key-drips_page { position: relative; z-index: 3; pointer-events: none; }
  .st-key-drips_home iframe, .st-key-drips_page iframe { pointer-events: none; }
  .st-key-drips_home { margin-bottom: -900px; }
  .st-key-drips_page { margin-bottom: -582px; }
  .st-key-hero { margin-top: 14.5rem; flex: none; position: relative; z-index: 1; pointer-events: none; }
  .st-key-drop { position: relative; z-index: 2; background: #FFFFFF; border-radius: 30px; padding: clamp(1.2rem, 3vw, 2.4rem);
    margin-top: 1.4rem; box-shadow: 0 2px 0 #E9DFCC, 0 30px 60px -28px rgba(16,25,79,.38); }
  .st-key-drop [data-testid="stFileUploaderDropzone"] { background: #EEF0FC; border: 2.5px dashed #2236B0; border-radius: 22px;
    padding: 2.2rem 1.6rem; transition: background .2s; }
  .st-key-drop [data-testid="stFileUploaderDropzone"]:hover { background: #E0E4FA; }

  .hero-title { font: 800 clamp(2.5rem, 5.2cqw, 5rem)/1 'Bricolage Grotesque', sans-serif !important; letter-spacing: -.035em !important; color: #17193A;
    max-width: 11.5em; margin: 0; text-wrap: balance; }
  .lead { font-size: 1.2rem; line-height: 1.55; max-width: 34rem; color: #17193A; margin: 1.1rem 0 0; }
  .eyebrow { font-size: 1rem; color: #2236B0; font-weight: 700; }
  .card { background: #FFFFFF; color: #17193A; border-radius: 22px; padding: 1.3rem 1.5rem; margin-bottom: 1rem;
    box-shadow: 0 1px 0 #E9DFCC, 0 16px 34px -24px rgba(16,25,79,.45); }
  .pill { display: inline-block; padding: 4px 13px; border-radius: 999px; background: #F6E3B4; color: #17193A; font-size: .9rem;
    font-weight: 600; margin-right: 6px; }
  .needs { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); gap: 1.1rem 2rem; }
  .needs > :first-child { grid-column: 1 / -1; }
  .needs b { display: block; margin-bottom: .35rem; }
  .needs .pill { margin-bottom: 6px; }
  .pill.olive { background: #2236B0; color: #FFFFFF; }

  /* A dab of thick paint: irregular outline, light catching the top, a drip running out of it. */
  .dab { position: relative; display: inline-block; background: var(--c); width: 38px; height: 34px; flex: none;
    border-radius: 58% 42% 53% 47% / 52% 60% 40% 48%;
    box-shadow: inset 3px 4px 5px rgba(255,255,255,.42), inset -4px -6px 8px rgba(0,0,0,.24), 1px 4px 6px rgba(23,25,58,.26); }
  .dab::before { content: ""; position: absolute; left: 24%; top: 17%; width: 30%; height: 17%; border-radius: 50%;
    background: rgba(255,255,255,.62); filter: blur(1.5px); transform: rotate(-18deg); }
  .swatch { display: inline-flex; align-items: center; gap: 10px; margin: 6px 16px 6px 0; font-size: 1rem; color: #17193A; }
  .swatch:nth-child(even) .dab { transform: rotate(150deg) scaleX(-1); }
  .swatch.big { font: 700 1.25rem 'Bricolage Grotesque', sans-serif; }
  .swatch.big + .pill { display: table; margin: 14px 0 8px; }
  .swatch.big + .pill + br { display: none; }
  .swatch.big .dab { width: 74px; height: 62px; }
  .chip { height: 92px; }
  /* The number of a colour: the same on the pictures, in the instructions and on the mixes. */
  .num { display: inline-flex; align-items: center; justify-content: center; min-width: 1.55em; height: 1.55em; padding: 0 .3em; border-radius: 999px; box-sizing: border-box;
    background: #FFFFFF; color: #17193A; border: 3px solid var(--c, #17193A); box-shadow: 0 0 0 1px rgba(23,25,58,.35); font: 700 .8em/1 'Instrument Sans', sans-serif; vertical-align: .08em; }
  .do-list { margin: 0 0 1rem; padding-left: 1.2rem; line-height: 1.65; }
  .do-list li { margin-bottom: .45rem; }
  .dose { margin: .9rem 0 .2rem; }
  .dose b { display: block; font-size: .95rem; }
  .dose ul { list-style: none; margin: .5rem 0 0; padding: 0; }
  .dose li { display: flex; align-items: center; gap: 12px; margin: 0 0 .35rem; padding: 0; }
  .dose li > span:first-child { flex: none; width: 38px; height: 34px; display: grid; place-items: center; }
  .dose li .dab { scale: var(--k, 1); }
  .reuse { margin: .8rem 0 0; }
  /* The mixes of a step, side by side. */
  [class*="st-key-mix_"] { background: #FFFFFF; border-radius: 24px; padding: 1.2rem 1.3rem; box-shadow: 0 1px 0 #E9DFCC, 0 16px 34px -24px rgba(16,25,79,.45); }
  [class*="st-key-mix_"] .swatch.big { margin-right: 0; line-height: 1.15; }
  .chip .dab { width: min(100%, 118px); height: 58px; }
  .chip .dab::after, .swatch.big .dab::after { content: ""; position: absolute; left: var(--x, 62%); top: 62%; width: 13px; height: var(--l, 40px);
    background: var(--c); border-radius: 0 0 9px 9px;
    box-shadow: inset 3px -3px 3px rgba(255,255,255,.3), inset -3px -4px 4px rgba(0,0,0,.22), 1px 4px 5px rgba(23,25,58,.2);
    -webkit-mask: linear-gradient(#0000 4%, #000 45%) no-clip; mask: linear-gradient(#0000 4%, #000 45%) no-clip; }
  .swatch.big .dab::after { height: 30px; width: 10px; }
  @media (prefers-reduced-motion: no-preference) {
    .chip .dab::after { animation: run 1.5s cubic-bezier(.3,.1,.2,1) both; transform-origin: top; }
    @keyframes run { from { height: 8px; } }
  }

  /* The step picture is shown like a stretched canvas on a wall. */
  .st-key-canvas img { border-radius: 3px; box-shadow: 0 0 0 1px rgba(23,25,58,.06), 5px 5px 0 #E6DBC6, 0 34px 50px -26px rgba(16,25,79,.6); }

  /* History: a quiet list, one thumbnail and one line per painting. */
  .stSidebar { border-right: 1px solid #EDE3D1; }
  .st-key-history button { justify-content: flex-start; gap: 9px; padding: 5px 7px; border-radius: 12px; min-height: 0; color: #17193A; }
  .st-key-history button:hover { background: #F5EEE1; color: #17193A; }
  .st-key-history button::before { content: ""; flex: none; width: 34px; height: 34px; border-radius: 8px; background: #EDE3D1 center / cover; }
  .st-key-history button > div { min-width: 0; justify-content: flex-start; }
  .st-key-history button p { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; white-space: normal; text-align: left; font-size: .85rem; line-height: 1.25; }

  .st-key-top_language { position: absolute; top: .8rem; right: 1rem; width: fit-content !important; z-index: 1000000; background: #FFFFFF; border-radius: 999px;
    box-shadow: 0 2px 8px rgba(16,25,79,.3); }

  .center { text-align: center; }
  .center h1 { font: 800 clamp(2rem, 4vw, 3.2rem)/1.05 'Bricolage Grotesque', sans-serif; letter-spacing: -.03em; margin: 2rem 0 .5rem; color: #17193A; }
  .center p { margin: 0; font-size: 1.1rem; color: #55566F; }
  .phases { display: flex; flex-wrap: wrap; justify-content: center; gap: .6rem 1.8rem; list-style: none; margin: 0; padding: 0; }
  .phases li { display: flex; align-items: center; gap: .6rem; margin: 0; color: #55566F; }
  .phases li b { width: 36px; height: 33px; border-radius: 58% 42% 53% 47% / 52% 60% 40% 48%; display: grid; place-items: center;
    font-size: .95rem; background: #F3EADB; color: #17193A; }
  .phases .past b { background: #0B7A5E; color: #FFFFFF; }
  .phases .now b { background: #2236B0; color: #FFFFFF; box-shadow: inset 3px 3px 4px rgba(255,255,255,.35), 0 4px 8px rgba(23,25,58,.3); }
  .phases .now { color: #17193A; font-weight: 700; }
  .tile { display: flex; flex-direction: column; gap: .15rem; min-height: 5.4rem; }
  [class*="st-key-tile_"] { margin-bottom: 1.6rem; }
  [class*="st-key-tile_step_"] .tile { min-height: 2.8rem; }
  .tile b { font-size: 1.05rem; line-height: 1.25; color: #17193A; }
  .tile span { color: #55566F; font-size: .92rem; }
  .tile .pill { font-size: .8rem; }
  /* Cards side by side, as many as the width allows: two on a phone. */
  [class*="st-key-flow_"] { display: grid !important; grid-template-columns: repeat(auto-fill, minmax(min(46%, 235px), 1fr)); gap: 1.6rem 1.4rem; }
  [class*="st-key-flow_"] > * { width: auto !important; min-width: 0; }
  .soon-card img { display: block; width: 100%; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 14px; }
  .soon-card.upright img { aspect-ratio: 3 / 4; border-radius: 6px; box-shadow: 2px 3px 4px #0002, 8px 14px 22px #0002; }
  .soon-card b { display: block; margin-top: .7rem; font-size: 1.02rem; line-height: 1.25; color: #17193A; }
  .soon-card span { color: #55566F; font-size: .9rem; }
  /* The heart sits on the corner of the picture. */
  [class*="st-key-tile_"], [class*="st-key-soon_"] { position: relative; }
  [class*="st-key-fav_"] { position: absolute !important; top: 10px; right: 10px; z-index: 2; width: auto !important; }
  [class*="st-key-fav_"] button { width: 42px; height: 42px; min-height: 0; padding: 0; border: 0; border-radius: 50%; background: #FFFFFF; color: #17193A; box-shadow: 0 2px 8px rgba(16,25,79,.3); }
  [class*="st-key-fav_on_"] button, [class*="st-key-fav_on_"] button:hover { background: #E5391E; color: #FFFFFF; }
  .peek { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(30%, 190px), 1fr)); gap: 1.2rem 1rem; list-style: none; margin: 0 !important; padding: 0 !important; }
  .peek li, .rank li { margin: 0 !important; }
  .peek li { padding: 0; font-size: .88rem; line-height: 1.3; color: #17193A; }
  .peek img { display: block; width: 100%; border-radius: 6px; margin-bottom: .4rem; box-shadow: 0 0 0 1px rgba(23,25,58,.08); }
  .rank { list-style: none; margin: 0 !important; padding: 0 !important; }
  .rank li { display: grid; grid-template-columns: 2rem 64px minmax(0, 1fr) auto; gap: 1rem; align-items: center; margin: 0; padding: .6rem 0; border-bottom: 1px solid #E9DFCC; }
  .rank img { width: 64px; height: 64px; object-fit: cover; border-radius: 8px; display: block; }
  .rank .n { font-weight: 700; color: #55566F; }
  .rank .likes { font-weight: 700; color: #17193A; white-space: nowrap; }
  .muted { color: #55566F; font-size: 1rem; }
  /* One colour of paint for each place. Every text keeps a contrast of 4.5 or more on its colour. */
  .st-key-gallery, .st-key-back_gallery, .st-key-works_gallery { --paint: #2236B0; }
  .st-key-works, .st-key-get_tracing { --paint: #0B7A5E; }
  .st-key-new_painting, .st-key-get_pdf { --paint: #F7C93B; --on: #17193A; }
  .st-key-supplies { --paint: #F2A2B4; --on: #17193A; }
  .st-key-remarks { --paint: #6B3FA0; }
  .st-key-ranking, .st-key-review_open, .st-key-review_back, .st-key-review_finish, [class*="st-key-review_send_"], .st-key-photo_later { --paint: #C92F17; }
  :is(.st-key-gallery, .st-key-back_gallery, .st-key-works_gallery, .st-key-works, .st-key-get_tracing, .st-key-new_painting, .st-key-get_pdf, .st-key-supplies, .st-key-remarks,
    .st-key-ranking, .st-key-review_open, .st-key-review_back, .st-key-review_finish, [class*="st-key-review_send_"], .st-key-photo_later) button {
    background: var(--paint); color: var(--on, #FFFFFF); border-color: transparent; font-weight: 600; transition: transform .15s, box-shadow .15s; }
  :is(.st-key-gallery, .st-key-back_gallery, .st-key-works_gallery, .st-key-works, .st-key-get_tracing, .st-key-new_painting, .st-key-get_pdf, .st-key-supplies, .st-key-remarks,
    .st-key-ranking, .st-key-review_open, .st-key-review_back, .st-key-review_finish, [class*="st-key-review_send_"], .st-key-photo_later) button:hover {
    background: var(--paint); color: var(--on, #FFFFFF); transform: translateY(-2px); box-shadow: 0 8px 16px -8px var(--paint); }
  /* The review: a sheet with a stripe of the five paints, and one tinted block for each question. */
  .st-key-review, .st-key-review_invite { background: #FFFFFF linear-gradient(90deg, #C92F17 0 20%, #F7C93B 20% 40%, #0B7A5E 40% 60%, #2236B0 60% 80%, #F2A2B4 80%) top / 100% 10px no-repeat;
    border: 0; border-radius: 24px; padding: 2rem 1.6rem 1.6rem; box-shadow: 0 1px 0 #E9DFCC, 0 22px 44px -26px rgba(16,25,79,.5); }
  .ask { border-radius: 14px; padding: .8rem 1rem; color: #17193A; }
  .ask b { display: block; font: 700 1.15rem/1.3 'Bricolage Grotesque', sans-serif; }
  .ask span { display: block; margin-top: .25rem; }
  .ask.photo { background: #FFE9A8; }
  .ask.mood { background: #FBD3DC; }
  .st-key-review [data-testid="stFileUploaderDropzone"] { background: #FFF8E0; border: 2.5px dashed #C98A00; border-radius: 16px; }
  .st-key-review [data-testid="stFeedback"] button, .st-key-review [class*="st-key-face_"] button { color: #C92F17; transform: scale(1.35); margin: .4rem .5rem; }
  .st-key-review [class*="st-key-face_"] button:nth-of-type(2) { color: #B85A00; }
  .st-key-review [class*="st-key-face_"] button:nth-of-type(3) { color: #8A6A00; }
  .st-key-review [class*="st-key-face_"] button:nth-of-type(4) { color: #0B7A5E; }
  .st-key-review [class*="st-key-face_"] button:nth-of-type(5) { color: #2236B0; }
  .st-key-review textarea { background: #EEF0FC; border-radius: 14px; }
  @media (prefers-reduced-motion: reduce) { .stButton button:hover { transform: none !important; } }
  @media (max-width: 720px) { .st-key-hero { margin-top: 13.5rem; } .chip .dab { height: 46px; } }
</style>
"""
)


def dab(hex_: str, i: int = 0) -> str:
    """A dab of thick paint; `i` varies where its drip runs and how far."""
    return f'<i class="dab" style="--c:{hex_};--x:{(62, 26, 48, 70, 36)[i % 5]}%;--l:{(44, 30, 52, 36, 48)[i * 3 % 5]}px"></i>'


def drips(colours: list[str] | None = None, splash: bool = True, short: bool = False) -> None:
    """Paint running down from the top of the page: the studio's colours, or those of the painting."""
    home = colours is None
    with st.container(key="drips_home" if home else "drips_page", gap=None):
        st.iframe(drips_scene(colours, room_for_title=home, short=short), height=900 if home else 760, tab_index=-1, alt=t("alt_drips"))
        st.html(touch_script(colours, splash), unsafe_allow_javascript=True)


# --------------------------------------------------------------------------- state

ss = st.session_state
ss.setdefault("page", "home")
ss.setdefault("artwork", None)
ss.setdefault("course_id", None)
ss.setdefault("step", 1)
ss.setdefault("materials", None)
ss.setdefault("lang", "fr")
ss.setdefault("account", None)  # signed-in account, public mode only


def where(text: str) -> str:
    """Offline analyses use fixed region keys; an AI analysis writes its own sentence, shown as is."""
    return t(text) if text in STRINGS else text


def t(key: str, **kwargs) -> str:
    return _t(key, ss.lang, **kwargs)


def go(page: str) -> None:
    ss.page = page
    st.rerun()


# --------------------------------------------------------------------------- API helpers


def quota_allows() -> bool:
    """Shows what is left, if there is a limit; False when nothing is."""
    q = api("GET", "/courses/quota")
    if q["limit"] is None:
        return True
    if not q["remaining"]:
        st.info(t("quota_none", limit=q["limit"]), icon=":material/event_repeat:")
        return False
    st.caption(t("quota_left", n=q["remaining"], limit=q["limit"]))
    return True


def is_admin() -> bool:
    """Creates and publishes tutorials. The API checks it again: this only decides what is shown."""
    return ss.account["is_admin"] if ss.account else app_mode() == "local"


def account_headers() -> dict:
    return {**API_HEADERS, "X-Account-Id": ss.account["id"]} if ss.account else API_HEADERS


def api(method: str, path: str, **kwargs):
    try:
        r = httpx.request(method, f"{API_URL}{path}", timeout=300, headers=account_headers(), **kwargs)
    except httpx.HTTPError:
        st.error(t("backend_down"))
        st.stop()
    if r.status_code == 401 and ss.account:  # the account was deleted from another device
        ss.clear()
        if signed_in():
            st.logout()
        st.rerun()
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", r.text)
        except ValueError:
            detail = r.text
        st.error(t("error", detail=detail))
        st.stop()
    return r.json() if r.content else None


def fetch_bytes(path: str) -> bytes:
    return _fetch_bytes(path, ss.account["id"] if ss.account else None)


@st.cache_data(show_spinner=False, max_entries=120)
def _fetch_bytes(path: str, account_id: str | None) -> bytes:
    """Cached for everyone: the account must be part of the key, or a private picture could be served to somebody else."""
    r = httpx.get(f"{API_URL}{path}", timeout=60, headers=account_headers())
    r.raise_for_status()
    return r.content


@st.cache_data(show_spinner=False, ttl=60)
def app_mode() -> str:
    return api("GET", "/health")["app_mode"]


@st.cache_data(show_spinner=False, ttl=600)
def plans() -> list[dict]:
    """The offers open today: a paid one stays hidden until it is "available" in knowledge/plans.json."""
    return [p for p in api("GET", "/plans") if p["available"]]


@st.cache_data(show_spinner=False, ttl=60, max_entries=50)
def remarks_waiting(account_id: str | None) -> int:
    """Shown beside the button of the administrator's page."""
    return sum(not r["handled"] for r in api("GET", "/feedback")) + sum(r["shown"] is None for r in api("GET", "/reviews"))


def signed_in() -> bool:
    return bool(getattr(st.user, "is_logged_in", False))


def open_course(c: dict, step: int | None = None) -> None:
    ss.course_id, ss.artwork, ss.materials = c["id"], {"id": c["artwork_id"]}, c["materials"]
    ss.step = api("GET", f"/courses/{c['id']}/progress")["current_step"]
    if step and 1 <= step <= len(c["steps"]):
        ss.step = step
    ss.overview_of = None  # decided by page_course: every step at a glance until the painting is started
    go("course")


def look_at(entry: dict) -> None:
    """Opens a tutorial without starting it; one already started resumes where the learner stopped."""
    open_course(api("GET", f"/courses/{entry['id']}"))


def sign_in(entry: dict | None = None) -> None:
    """entry: the painting the visitor was looking at."""
    if app_mode() == "local":  # the page was only being previewed (?vitrine=1): open the app
        st.query_params.clear()
        if entry:
            look_at(entry)
        go("home")
    if not hasattr(st.user, "is_logged_in"):  # no [auth] section in .streamlit/secrets.toml
        st.error(t("sign_in_unavailable"))
        return
    st.login()


@st.cache_data(show_spinner=False, ttl=600)
def pigments() -> list[dict]:
    return api("GET", "/knowledge/pigments")


@st.cache_data(show_spinner=False, ttl=600)
def brushes() -> list[dict]:
    return api("GET", "/knowledge/brushes")


def swatch(hex_: str, name: str, big: bool = False) -> str:
    return f'<span class="swatch{" big" if big else ""}">{dab(hex_)}{html.escape(name)}</span>'


def number(n: int, hex_: str) -> str:
    return f'<span class="num" style="--c:{hex_}">{n}</span>'


@st.cache_data(show_spinner=False, max_entries=300)
def numbered_picture(picture: bytes, places: tuple[tuple[int, str, float, float], ...]) -> bytes:
    """The picture of a step with the number of each colour where it goes."""
    img = Image.open(io.BytesIO(picture)).convert("RGB")
    r = max(img.size) * 0.026
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=r * 1.15)
    for n, hex_, x, y in places:
        x, y = x * img.width, y * img.height
        for radius, fill in ((r * 1.12, "#17193A"), (r * 1.04, hex_), (r * 0.8, "#FFFFFF")):
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)
        draw.text((x, y), str(n), font=font, fill="#17193A", anchor="mm", stroke_width=max(1, round(r * 0.03)), stroke_fill="#17193A")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def card(*rows: tuple[str, str]) -> None:
    """A cream card of 'Label — text' rows (text is escaped)."""
    inner = "<br><br>".join(f"<b>{html.escape(k)}</b> — {html.escape(v)}" for k, v in rows)
    st.markdown(f'<div class="card">{inner}</div>', unsafe_allow_html=True)


def eyebrow(text: str) -> None:
    st.markdown(f'<div class="eyebrow">{html.escape(text)}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- gallery

KINDS = ("mountain", "sea", "country", "trees", "sunset", "snow")


@st.cache_data(show_spinner=False, max_entries=200)
def card_picture(path: str, account_id: str | None) -> bytes:
    """Cards of a section have the same shape: landscape, or portrait for upright paintings."""
    img = Image.open(io.BytesIO(fetch_bytes(path))).convert("RGB")
    buf = io.BytesIO()
    ImageOps.fit(img, (720, 960) if img.height > 1.2 * img.width else (720, 540)).save(buf, format="JPEG", quality=84)
    return buf.getvalue()


@st.cache_data(show_spinner=False, max_entries=400)
def small_picture(path: str, account_id: str | None) -> bytes:
    img = Image.open(io.BytesIO(fetch_bytes(path))).convert("RGB")
    img.thumbnail((720, 720))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=82)
    return buf.getvalue()


def picture_grid(items: list[dict], key: str, card: Callable[[dict], None], per_row: int = 3) -> None:
    """Cards in rows, with a filter by kind of landscape when there are enough of them to need one."""
    kinds = [k for k in KINDS if any(i["kind"] == k for i in items)]
    if len(items) > 6 and len(kinds) > 1:
        kind = st.pills(t("kind"), kinds, format_func=lambda k: t(f"kind_{k}"), key=f"kind_{key}", label_visibility="collapsed")
        items = [i for i in items if kind in (None, i["kind"])]
    for start in range(0, len(items), per_row):
        for col, item in zip(st.columns(per_row, gap="medium"), items[start:start + per_row], strict=False):
            with col, st.container(key=f"tile_{key}_{item.get('id') or item['bank_id']}", height="stretch"):
                card(item)


COLLECTIONS = ("masters", "dolce_vita", "countryside", "tropical", "animals", "restroom", "classics")  # in the order of the page


def gallery_sections(tutorials: list[dict], card: Callable[[dict], None]) -> None:
    """The old masters and what is coming there, then the easy collections and what is coming there: the two kinds are never mixed.
    The filter also shows the favourites."""
    kept = {k: [c for c in tutorials if c.get("collection", "masters") == k] for k in COLLECTIONS}
    found = [k for k in COLLECTIONS if kept[k]]
    choices = (["favourites"] if favourites() else []) + (found if len(found) > 1 else [])
    only = st.pills(t("collection"), choices, format_func=lambda k: t("my_favourites" if k == "favourites" else f"collection_{k}"), key="collection_gallery", label_visibility="collapsed") if choices else None
    if only == "favourites":
        liked = favourites()
        picture_grid([c for c in tutorials if c["painting"] in liked], "gallery_favourites", card, per_row=4)
        for kind in ("masters", "easy"):
            coming_grid(tutorials, "liked", kind, liked)
        return
    for k in found:
        if only in (None, k):
            if len(found) > 1:
                st.header(t(f"collection_{k}"))
                st.markdown(t(f"collection_{k}_lead"))
            picture_grid(kept[k], f"gallery_{k}", card, per_row=4)
            if k == "masters":
                coming_grid(tutorials, "gallery", "masters")
    if only is None:
        if "masters" not in found:
            coming_grid(tutorials, "gallery", "masters")
        coming_grid(tutorials, "gallery", "easy")


def favourites() -> set[str]:
    """Paintings this person likes, with or without a tutorial."""
    if "favourites" not in ss:
        ss.favourites = set(api("GET", "/favourites"))
    return ss.favourites


@st.fragment
def heart(painting: str, title: str, where_: str) -> None:
    """Only this button is drawn again after a click, not the page."""
    liked = painting in favourites()

    def switch() -> None:
        ss.favourites = set(api("DELETE" if liked else "PUT", f"/favourites/{painting}"))

    st.button("", icon=":material/favorite:", key=f"fav_{'on' if liked else 'off'}_{where_}_{painting}", on_click=switch,
              help=t("favourite_remove" if liked else "favourite_add", title=title))


def byline(card: dict) -> str:
    """Painter and date; the museum writes dates in English."""
    return " · ".join(x for x in (card["artist"], museum_date(card["date"], ss.lang)) if x)


def tutorial_card(c: dict, visitor: bool = False) -> None:
    st.image(card_picture(f"/catalogue/{c['id']}/image", None), width="stretch", alt=c["title"])
    if not visitor:
        heart(c["painting"], c["title"], "card")
    pills = f'<span class="pill">{t("n_steps", n=c["steps"])}</span>'
    st.html(f'<div class="tile"><b>{html.escape(c["title"])}</b><span>{html.escape(byline(c))}</span><div>{pills}</div></div>')
    resumed = bool(c.get("started")) and not visitor
    locked = c["locked"] and not visitor  # a visitor signs in first
    label = t("tutorial_locked" if locked else "tutorial_resume" if resumed else "tutorial_open")
    if st.button(label, key=f"choose_{c['id']}", type="secondary" if locked else "primary", width="stretch",
                 disabled=locked, icon=f":material/{'lock' if locked else 'brush' if resumed else 'visibility'}:"):
        if resumed:
            look_at(c)
        else:
            peek(c, visitor)


@st.cache_data(show_spinner=False, ttl=600, max_entries=80)
def preview_of(course_id: str, lang: str) -> dict:
    return api("GET", f"/catalogue/{course_id}/preview", params={"lang": lang})


def remember(course_id: str | None) -> None:
    """A visitor who signs in comes back to the painting they were looking at: signing in reloads the whole page."""
    value, age = (course_id, 1800) if course_id and course_id.isalnum() else ("", 0)
    st.html(f"<script>document.cookie = 'tableau={value}; path=/; max-age={age}; samesite=lax'</script>", unsafe_allow_javascript=True)


def peek(c: dict, visitor: bool = False) -> None:
    """The whole painting at a glance, without leaving the page nor starting anything."""
    @st.dialog(c["title"], width="large")
    def look() -> None:
        found = preview_of(c["id"], ss.lang)
        size = f"{found['width_cm']:g} × {found['height_cm']:g} cm"
        pills = "".join(f'<span class="pill">{html.escape(x)}</span>' for x in (size, t("n_steps", n=len(found["steps"])), t("n_colours", n=found["colours"])))
        st.html(f'{pills}<p style="margin:.6rem 0 0">{html.escape(t("peek_brushes", names=", ".join(found["brushes"])))}</p>')
        with st.container(horizontal=True, vertical_alignment="center"):
            if visitor:
                if st.button(t("peek_sign_in"), type="primary", icon=":material/login:", key="peek_sign_in"):
                    sign_in(c)
                st.caption(t("peek_sign_in_help"))
            else:
                if st.button(t("start_painting"), type="primary", icon=":material/brush:", key="peek_start"):
                    api("PUT", f"/courses/{c['id']}/progress", json={"current_step": 1, "completed_steps": []})
                    look_at(c)
                if st.button(t("peek_read"), icon=":material/menu_book:"):
                    look_at(c)
        steps = "".join(f'<li><img src="{s["picture"]}" alt="">{s["number"]}. {html.escape(s["title"])}</li>' for s in found["steps"])
        st.html(f'<ul class="peek">{steps}</ul>')
        if app_mode() == "public":
            remember(c["id"] if visitor else None)

    look()


COMING = Path(__file__).with_name("static") / "coming"


def coming_paintings(tutorials: list[dict]) -> list[dict]:
    """What has no tutorial yet: the drawn collections first, then the landscapes of the bank."""
    ready = {c["painting"] for c in tutorials}
    drawn = [{"painting": p["id"], "picture": f"collections/{p['image']}", "title": p["title"][ss.lang], "about": t(f"collection_{name}"), "collection": name, "upright": True}
             for name, cards in landing.collections().items() for p in cards]
    bank = [{"painting": f"met-{p['bank_id']}", "picture": f"coming/{p['bank_id']}.jpg", "title": p["title_fr" if ss.lang == "fr" else "title_en"], "about": byline(p), "collection": "masters", "upright": False}
            for p in json.loads((COMING / "cards.json").read_text("utf-8"))]
    return [p for p in drawn + bank if p["painting"] not in ready]


def soon_html(p: dict) -> str:
    picture = landing.locked(f'<img src="app/static/{p["picture"]}" alt="" loading="lazy">', t)
    return (f'<div class="soon-card{" upright" if p["upright"] else ""}">{picture}'
            f'<b>{html.escape(p["title"])}</b><span>{html.escape(p["about"])}</span></div>')


SOON_AT_ONCE = 8  # the others open on demand, so that the next section stays close


def coming_grid(tutorials: list[dict], key: str, kind: str, only: set[str] | None = None) -> None:
    """One kind of painting at a time, under the tutorials of the same kind: "masters" (the landscapes) or "easy" (the drawn
    collections). In colour, with a heart for the ones people would like to paint. only: keep these paintings."""
    cards = [p for p in coming_paintings(tutorials) if p["upright"] == (kind == "easy") and (only is None or p["painting"] in only)]
    if not cards:
        return
    st.html(landing.LOCK_CSS)
    st.subheader(t(f"coming_{kind}"))
    st.markdown(t("coming_lead_vote"))

    def grid(group: list[dict], part: str) -> None:
        with st.container(key=f"flow_{key}_{kind}_{part}"):
            for p in group:
                with st.container(key=f"soon_{key}_{p['painting']}", gap=None):
                    st.html(soon_html(p))
                    heart(p["painting"], p["title"], f"soon_{key}")

    grid(cards[:SOON_AT_ONCE], "first")
    if rest := cards[SOON_AT_ONCE:]:
        with st.expander(t("coming_more", n=len(rest))):
            grid(rest, "rest")


def public_photo(address: str) -> str:
    """The photo of a review as a data address; empty when it has none or it cannot be read."""
    try:
        return "data:image/jpeg;base64," + base64.b64encode(small_picture(f"/reviews/public/{address}", None)).decode() if address else ""
    except (httpx.HTTPError, OSError):
        return ""


MASTERS_SHOWN = 3  # a taste: the whole gallery is seen after signing in


def landing_masters(tutorials: list[dict]) -> None:
    """A few landscapes whose steps can be looked at, first on the page; the ones already at the top of the page only if there are no others."""
    masters = [c for c in tutorials if c.get("collection", "masters") == "masters"]
    masters.sort(key=lambda c: any(c["painting"] == f"met-{Path(f).stem.removeprefix('hero-')}" for f, _ in landing.HERO))
    if masters:
        st.html(f'<section class="l-section"><h2>{html.escape(t("land_masters_title"))}</h2><p>{html.escape(t("land_masters_text"))}</p></section>')
        picture_grid(masters[:MASTERS_SHOWN], "landing", lambda c: tutorial_card(c, visitor=True))


# --------------------------------------------------------------------------- access


def language_switch() -> None:
    """Top right corner of every page."""
    with st.container(key="top_language", width="content"):
        st.segmented_control(
            f"{_t('language', 'fr')} / {_t('language', 'en')}", list(LANGS), format_func=LANGS.get,
            default=ss.lang, key="lang_switch", label_visibility="collapsed", required=True,
        )


def pause_when_idle() -> None:
    """Online, a page left open is paid for: see pause.js and server.py."""
    if not os.environ.get("K_SERVICE"):
        return
    place = f"{ss.course_id}.{ss.step}" if ss.page == "course" and str(ss.course_id).isalnum() else ""
    script = Path(__file__).with_name("pause.js").read_text("utf-8")
    minutes = float(os.environ.get("PAUSE_MINUTES", 15))
    words = json.dumps({"text": t("pause_text"), "button": t("pause_resume")})
    script = script.replace("__PLACE__", place).replace("__WORDS__", words).replace("__IDLE_MS__", str(int(minutes * 60_000)))
    st.html(f"<script>{script}</script>", unsafe_allow_javascript=True)


def page_footer() -> None:
    pause_when_idle()
    health = api("GET", "/health")
    footer.render(t, health["app_mode"] == "public", health["llm_provider"], *CONTACT)


ss.lang = ss.get("lang_switch") or ss.lang
language_switch()

@st.cache_data(show_spinner=False, ttl=60)
def visitor_catalogue(lang: str) -> list[dict]:
    """The same for every visitor who has not signed in."""
    return api("GET", "/catalogue", params={"lang": lang}) or []


if (app_mode() == "public" and not signed_in()) or (app_mode() == "local" and "vitrine" in st.query_params):
    catalogue = visitor_catalogue(ss.lang)
    landing.render(t, plans(), drips, swatch, lambda pid: pigment_name(pid, next(p["name"] for p in pigments() if p["id"] == pid), ss.lang),
                   lambda bid: t("pencil") if bid == "pencil" else brush_name(bid, next(b["name"] for b in brushes() if b["id"] == bid), ss.lang), ss.lang, sign_in,
                   Counter(c.get("collection", "masters") for c in catalogue), lambda: landing_masters(catalogue),
                   [r | {"picture": public_photo(r["photo"])} for r in api("GET", "/reviews/public", params={"lang": ss.lang})])
    page_footer()
    st.stop()
if app_mode() == "public" and not ss.account:
    who = {"issuer": st.user["iss"], "subject": st.user["sub"], "email": st.user.get("email") or "",
           "email_verified": st.user.get("email_verified") is True, "name": st.user.get("name") or ""}
    if httpx.post(f"{API_URL}/account", json=who, timeout=60, headers=API_HEADERS).status_code == 403:
        st.title(t("not_invited"))
        st.markdown(t("not_invited_help", email=html.escape(who["email"])))
        if st.button(t("sign_out"), icon=":material/logout:"):
            st.logout()
        page_footer()
        st.stop()
    ss.account = api("POST", "/account", json=who)

# --------------------------------------------------------------------------- sidebar

@st.cache_data(show_spinner=False, max_entries=200)
def thumbnail(course_id: str, account_id: str | None) -> str:
    """Small square preview as a data URI; empty if the picture cannot be read."""
    try:
        img = Image.open(io.BytesIO(fetch_bytes(f"/courses/{course_id}/original?small=true"))).convert("RGB")
    except (httpx.HTTPError, OSError):
        return ""
    buf = io.BytesIO()
    ImageOps.fit(img, (88, 88)).save(buf, format="JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def course_title(c: dict) -> str:
    return (c.get("published") or {}).get("title") or (c.get("analysis") or {}).get("subject") or t("course")


with st.sidebar:
    if st.button(t("gallery"), icon=":material/gallery_thumbnail:", key="gallery", width="stretch"):
        ss.artwork, ss.course_id, ss.step = None, None, 1
        go("home")
    if is_admin() and st.button(t("new_painting"), icon=":material/add:", key="new_painting", width="stretch"):
        ss.artwork, ss.course_id, ss.step = None, None, 1
        go("create")
    if st.button(t("works"), icon=":material/wall_art:", key="works", width="stretch"):
        go("works")
    if is_admin() and st.button(t("supplies"), icon=":material/shopping_bag:", key="supplies", width="stretch"):
        go("supplies")
    if is_admin():
        waiting = remarks_waiting(ss.account["id"] if ss.account else None)
        if st.button(t("remarks") + (f" ({waiting})" if waiting else ""), icon=":material/forum:", key="remarks", width="stretch"):
            go("remarks")
        if st.button(t("ranking"), icon=":material/favorite:", key="ranking", width="stretch"):
            go("ranking")
    courses = [c for c in api("GET", "/courses", params={"lang": ss.lang}) if c["status"] == "done"][:12]
    with st.container(key="history", gap=None):
        st.caption(t("my_courses") if courses else t("no_courses"))
        for c in courses:
            key = f"open_{c['id']}"
            draft = f"{t('draft')} · " if ss.account and c["owner"] and not c["published"] else ""
            if st.button(draft + course_title(c), key=key, type="tertiary", width="stretch"):
                open_course(c)
        current = f"open_{ss.course_id}" if ss.page == "course" else "none"
        st.html(f"<style>.st-key-{current} button {{ background: #F1E8D8; font-weight: 600; }}</style>")
        history_pictures = st.empty()  # filled once the page itself is shown
    if ss.account:
        if st.button(t("account"), icon=":material/person:", type="tertiary"):
            go("account")
        if st.button(t("sign_out"), icon=":material/logout:", type="tertiary"):
            st.logout()


# --------------------------------------------------------------------------- pages


def page_account() -> None:
    account = ss.account
    drips([])
    st.title(account["name"] or t("account"))
    st.markdown(html.escape(account["email"]))
    paints_button()
    st.html(landing.CSS)
    offers = plans() if len(plans()) > 1 else []  # nothing to compare while everything is free
    for col, plan, colour in zip(st.columns(len(offers) or 1, gap="medium"), offers, landing.PLAN_COLOURS):
        with col, st.container(key=f"plan_{plan['id']}"):
            st.html(landing.plan_card(plan, t, colour))
            mine = plan["id"] == account["plan"]
            st.button(t("plan_current") if mine else t("plan_soon"), key=f"choose_{plan['id']}", disabled=True, width="stretch")
    my_feedback()
    st.space("medium")
    if st.button(t("delete_title"), icon=":material/delete:", type="tertiary"):
        confirm_delete()


def my_feedback() -> None:
    """Everything this account has sent, the latest first."""
    sent = api("GET", "/account/feedback", params={"lang": ss.lang})
    st.header(t("my_feedback"))
    entries = [(r["at"], r, t("remarks_step", i=r["step"], title=r["course_title"] or t("course")), t("remarks_handled" if r["handled"] else "my_feedback_waiting")) for r in sent["remarks"]]
    entries += [(r["at"], r, r["course_title"] or t("course"), f'{landing.FACES[r["rating"]]} {t("review_" + str(r["rating"]))}') for r in sent["reviews"]]
    if not entries:
        st.caption(t("my_feedback_none"))
    for at, r, title, state in sorted(entries, key=lambda e: e[0], reverse=True):
        with st.container(border=True):
            st.html(f'<b>{html.escape(title)}</b> <span class="pill">{html.escape(state)}</span>')
            if r["text"]:
                st.text(r["text"])
            st.caption(datetime.fromisoformat(at).strftime("%d/%m/%Y"))


def confirm_delete() -> None:
    @st.dialog(t("delete_title"))
    def ask() -> None:
        st.write(t("delete_text"))
        if st.button(t("delete_confirm"), type="primary"):
            api("DELETE", "/account")
            ss.account = None
            st.logout()

    ask()


def paints_button() -> None:
    mine = ss.account["pigment_ids"]
    label = t("my_paints", n=len(mine)) if mine else t("my_paints_default")
    if st.button(label, icon=":material/palette:", key="my_paints", type="tertiary"):
        go("paints")


def page_gallery() -> None:
    """What every signed-in person sees first: the tutorials ready to be painted."""
    drips([])
    st.title(t("gallery_title"))
    st.markdown(t("gallery_lead"))
    if ss.account:
        paints_button()
    tutorials = api("GET", "/catalogue", params={"lang": ss.lang})
    if not tutorials:
        st.info(t("gallery_empty_admin" if is_admin() else "gallery_empty"), icon=":material/brush:")
    gallery_sections(tutorials, tutorial_card)
    if ss.account and "came_back" not in ss:  # just signed in: open the painting they were looking at
        ss.came_back = True
        paused, _, step = str(st.context.cookies.get("reprise") or "").partition(".")  # left by pause.js
        if any(c["id"] == paused and not c["locked"] for c in tutorials):
            open_course(api("GET", f"/courses/{paused}"), int(step) if step.isdigit() else None)
        seen = st.context.cookies.get("tableau")
        if entry := next((c for c in tutorials if c["id"] == seen and not c["locked"] and not c.get("started")), None):
            peek(entry)
        elif seen:
            remember(None)


def page_paints() -> None:
    """The learner's own tubes: every mix of the gallery follows them."""
    drips([])
    st.title(t("paints_title"))
    st.markdown(t("paints_lead"))
    chosen = paints_form(ss.account["pigment_ids"])
    if not chosen:
        st.warning(t("need_paint"))
    back = "course" if ss.course_id else "home"
    with st.container(horizontal=True):
        if st.button(t("back"), icon=":material/arrow_back:"):
            go(back)
        if st.button(t("paints_save"), type="primary", icon=":material/check:", disabled=not chosen):
            ss.account = api("PUT", "/account/paints", json={"pigment_ids": chosen})
            go(back)


def bank_card(p: dict) -> None:
    st.image(card_picture(f"/bank/{p['bank_id']}/image", ss.account["id"] if ss.account else None), width="stretch", alt=p["title_fr"])
    title = html.escape(p[f"title_{ss.lang}"])
    st.html(f'<div class="tile"><b>{title}</b><span>{html.escape(byline(p))}</span></div>')
    if st.button(t("bank_use"), key=f"use_{p['bank_id']}", icon=":material/auto_awesome:", width="stretch"):
        ss.artwork, ss.course_id = api("POST", f"/bank/{p['bank_id']}/artwork"), None
        go("materials")


def page_create() -> None:
    """Administrators (and the local studio): choose a painting of the bank."""
    drips([])
    st.title(t("create_title"))
    st.markdown(t("create_lead"))
    if paintings := api("GET", "/bank"):
        picture_grid(paintings, "bank", bank_card, per_row=4)
        st.caption(t("bank_credit"))
    else:
        st.info(t("bank_empty"), icon=":material/image:")


def page_ranking() -> None:
    """Administrators only: the paintings people like most, to know which tutorial to publish next."""
    drips([])
    st.title(t("ranking"))
    st.markdown(t("ranking_lead"))
    likes, tutorials = api("GET", "/favourites/count"), api("GET", "/catalogue", params={"lang": ss.lang})
    known = {p["painting"]: (p["title"], p["about"], f"app/static/{p['picture']}", False) for p in coming_paintings(tutorials)}
    for c in tutorials:
        if c["painting"] in likes:
            picture = base64.b64encode(card_picture(f"/catalogue/{c['id']}/image", None)).decode()
            known[c["painting"]] = (c["title"], byline(c) or t(f"collection_{c['collection']}"), f"data:image/jpeg;base64,{picture}", True)
    rows = [(n, *known[p]) for p, n in likes.items() if p in known]
    if not rows:
        st.info(t("ranking_none"), icon=":material/favorite:")
        return
    st.html('<ol class="rank">' + "".join(
        f'<li><span class="n">{i}</span><img src="{picture}" alt=""><div><b>{html.escape(title)}</b><br><span class="muted">{html.escape(about)}</span> '
        f'<span class="pill{" olive" if out else ""}">{html.escape(t("ranking_out" if out else "coming"))}</span></div><span class="likes">{html.escape(t("ranking_likes" if n > 1 else "ranking_like", n=n))}</span></li>'
        for i, (n, title, about, picture, out) in enumerate(rows, 1)) + "</ol>")


def page_works() -> None:
    """The paintings this person has finished, with the photo they took."""
    drips([])
    st.title(t("works"))
    works = api("GET", "/account/works", params={"lang": ss.lang})
    st.markdown(t("works_lead" if works else "works_none"))
    if not works:
        if st.button(t("gallery"), type="primary", icon=":material/gallery_thumbnail:", key="works_gallery"):
            go("home")
        return
    with st.container(key="flow_works"):
        for w in works:
            with st.container(key=f"soon_work_{w['course_id']}"):
                if w["photo"]:
                    st.image(fetch_bytes(f"/courses/{w['course_id']}/review/photo?v={w['photo']}"), width="stretch", alt=t("works_alt", title=w["title"]))
                else:
                    st.image(small_picture(f"/courses/{w['course_id']}/original", ss.account["id"] if ss.account else None), width="stretch", alt=w["title"])
                    st.caption(t("works_model"))
                when = datetime.fromisoformat(w["at"]).strftime("%d/%m/%Y") if w["at"] else ""
                st.html(f'<div class="tile" style="min-height:0"><b>{html.escape(w["title"])}</b><span>{landing.FACES.get(w["rating"], "")} {html.escape(t("works_done", date=when))}</span></div>')
                if st.button(t("works_change" if w["photo"] else "works_add"), key=f"photo_{w['course_id']}", icon=":material/add_a_photo:", type="secondary" if w["photo"] else "primary", width="stretch"):
                    ss[f"changing_review_{w['course_id']}"] = True
                    c = api("GET", f"/courses/{w['course_id']}")
                    ss.course_id, ss.artwork, ss.materials, ss.step = c["id"], {"id": c["artwork_id"]}, c["materials"], len(c["steps"])
                    ss.overview_of, ss.overview = c["id"], False
                    go("review")


def page_supplies() -> None:
    """Administrators only: the shopping links of the material, not shown to learners yet."""
    st.title(t("supplies"))
    st.markdown(t("supplies_lead"))
    st.caption(t("supplies_how"))
    items, edited = api("GET", "/supplies", params={"lang": ss.lang}), {}
    with st.form("supplies_form", border=False):
        for kind in ("basics", "brushes", "paints"):
            st.subheader(t(f"supplies_{kind}"))
            for item in (i for i in items if i["kind"] == kind):
                with st.container(horizontal=True, vertical_alignment="bottom"):
                    edited[item["id"]] = st.text_input(item["name"], item["url"], key=f"supply_{item['id']}", placeholder="https://", max_chars=2000).strip()
                    st.link_button(t("supplies_open"), item["search_url"], icon=":material/search:")
        saved = st.form_submit_button(t("supplies_save"), type="primary", icon=":material/save:")
    if saved:
        if bad := [i["name"] for i in items if edited[i["id"]] and not edited[i["id"]].startswith("https://")]:
            st.error(t("supplies_bad", names=", ".join(bad)))
        else:
            api("PUT", "/supplies", json={"links": edited})
            st.success(t("supplies_saved"))


def page_remarks() -> None:
    """What learners did not understand, for the administrator."""
    drips([])
    st.title(t("remarks"))
    st.markdown(t("remarks_lead"))
    remarks = api("GET", "/feedback", params={"lang": ss.lang})
    if not remarks:
        st.info(t("remarks_none"), icon=":material/forum:")
    for r in remarks:
        with st.container(border=True, key=f"remark_{r['id']}"):
            st.subheader(r["course_title"] or t("course"))
            handled = f'<span class="pill">{t("remarks_handled")}</span>' if r["handled"] else ""
            st.html(f'<b>{html.escape(t("remarks_step", i=r["step"], title=r["step_title"]))}</b> '
                    f'<span class="pill olive">{html.escape(t("remark_" + r["reason"]))}</span>{handled}')
            st.text(r["text"])  # written by a learner: shown as is, never as formatting
            who = " · ".join(x for x in (r["name"], r["email"], datetime.fromisoformat(r["at"]).strftime("%d/%m/%Y")) if x)
            st.html(f'<span style="color:{MUTED}">{html.escape(who)}</span>')
            with st.container(horizontal=True):
                if r["course_title"] and st.button(t("remarks_open"), key=f"see_{r['id']}", icon=":material/visibility:"):
                    c = api("GET", f"/courses/{r['course_id']}")
                    ss.course_id, ss.artwork, ss.materials, ss.step = c["id"], {"id": c["artwork_id"]}, c["materials"], r["step"]
                    ss.overview_of, ss.overview = c["id"], False
                    go("course")
                if st.button(t("remarks_undo" if r["handled"] else "remarks_done"), key=f"handle_{r['id']}", icon=":material/undo:" if r["handled"] else ":material/check:"):
                    api("PUT", f"/feedback/{r['id']}", json={"handled": not r["handled"]})
                    remarks_waiting.clear()
                    st.rerun()
                if r["handled"] and st.button(t("remarks_delete"), key=f"erase_{r['id']}", icon=":material/delete:", type="tertiary"):
                    api("DELETE", f"/feedback/{r['id']}")
                    st.rerun()


def page_reviews() -> None:
    """In the page of the remarks: what painters say once they have finished, and what the public page shows of it."""
    st.header(t("reviews"))
    st.markdown(t("reviews_lead"))
    reviews = api("GET", "/reviews", params={"lang": ss.lang})
    if not reviews:
        st.info(t("reviews_none"), icon=":material/reviews:")

    def choose(r: dict, shown: bool) -> None:
        api("PUT", f"/reviews/{r['id']}", json={"shown": shown})
        remarks_waiting.clear()
        st.rerun()

    for r in reviews:
        with st.container(border=True, key=f"review_{r['id']}"):
            st.subheader(r["course_title"] or t("course"))
            state = f'<span class="pill olive">{t("reviews_shown")}</span>' if r["shown"] else ""
            st.html(f'{landing.FACES[r["rating"]]} <b>{html.escape(t("review_" + str(r["rating"])))}</b> {state}')
            if r["text"]:
                st.text(r["text"])  # written by a learner: shown as is, never as formatting
            if r["photo"]:
                st.image(fetch_bytes(f"/reviews/{r['id']}/photo?v={r['photo']}"), width=320, alt=t("works_alt", title=r["course_title"]))
                st.caption(t("reviews_photo_yes" if r["photo_public"] else "reviews_photo_no"))
            who = " · ".join(x for x in (r["name"], r["email"], datetime.fromisoformat(r["at"]).strftime("%d/%m/%Y")) if x)
            st.html(f'<span style="color:{MUTED}">{html.escape(who)}</span>')
            can_show = r["public"] and bool(r["text"] or r["photo"] and r["photo_public"])
            if not can_show:
                st.caption(t("reviews_no_text" if r["public"] else "reviews_private"))
            with st.container(horizontal=True):
                if can_show and not r["shown"] and st.button(t("reviews_show"), key=f"show_{r['id']}", icon=":material/public:"):
                    choose(r, True)
                if r["shown"] is not False and st.button(t("reviews_hide"), key=f"hide_{r['id']}", icon=":material/visibility_off:"):
                    choose(r, False)
                if r["shown"] is False and st.button(t("remarks_delete"), key=f"erase_review_{r['id']}", icon=":material/delete:", type="tertiary"):
                    api("DELETE", f"/reviews/{r['id']}")
                    st.rerun()


def finish_painting(c: dict) -> None:
    """Not every step is ticked: one button says the painting is finished, then the review and the photo open."""
    with st.container(border=True, key="review_invite"):
        st.subheader(t("review_not_yet"))
        st.markdown(t("review_not_yet_lead"))
        if st.button(t("review_finish"), type="primary", icon=":material/done_all:", key="review_finish"):
            save_progress(c, len(c["steps"]), {s["number"] for s in c["steps"]})
            go("review")


def page_review() -> None:
    """The review and the photo of one painting, beside its model."""
    c = api("GET", f"/courses/{ss.course_id}", params={"lang": ss.lang})
    if st.button(t("review_back"), icon=":material/arrow_back:", key="review_back"):
        go("course")
    st.title(course_title(c))
    left, right = st.columns([1, 2], gap="large")
    left.image(small_picture(f"/courses/{c['id']}/original", ss.account["id"] if ss.account else None), width="stretch", alt=t("alt_original"))
    with right:
        done = api("GET", f"/courses/{c['id']}/progress")["completed_steps"]
        if len(done) == len(c["steps"]):
            review_form(c)
        else:
            finish_painting(c)


def review_form(c: dict) -> None:
    """Once every step is ticked: is the painter happy, a few words, and the photo of the painting."""
    mine = api("GET", f"/courses/{c['id']}/review")
    with st.container(border=True, key="review"):
        st.subheader(t("review_title"))
        changing = f"changing_review_{c['id']}"
        if mine and mine["photo"]:
            st.image(fetch_bytes(f"/courses/{c['id']}/review/photo?v={mine['photo']}"), width=320, alt=t("works_alt", title=course_title(c)))
        if mine and not ss.get(changing):
            st.markdown(f"{landing.FACES[mine['rating']]} {t('review_thanks')}")
            with st.container(horizontal=True):
                if not mine["photo"] and st.button(t("works_add"), icon=":material/add_a_photo:", type="primary", key="photo_later"):
                    ss[changing] = True
                    st.rerun()
                if st.button(t("review_change"), icon=":material/edit:", type="tertiary"):
                    ss[changing] = True
                    st.rerun()
                if mine["photo"] and st.button(t("photo_remove"), icon=":material/delete:", type="tertiary"):
                    api("DELETE", f"/courses/{c['id']}/review/photo")
                    st.rerun()
            return
        old = mine or {"rating": None, "text": "", "public": False, "photo_public": False}
        with st.form(f"review_form_{c['id']}", border=False):
            st.html(f'<div class="ask photo"><b>{t("photo_title")}</b><span>{t("photo_lead")}</span></div>')
            photo = st.file_uploader(t("photo_label"), type=["jpg", "jpeg", "png", "webp"], max_upload_size=12, key=f"photo_file_{c['id']}", help=t("photo_help"))
            st.html(f'<div class="ask mood"><b>{t("review_question")}</b></div>')
            face = st.feedback("faces", key=f"face_{c['id']}", default=old["rating"] - 1 if old["rating"] else None)
            st.caption(t("review_scale"))
            text = st.text_area(t("review_text"), value=old["text"], placeholder=t("review_hint"), max_chars=600, key=f"review_text_{c['id']}")
            public = st.checkbox(t("review_public"), value=old["public"], key=f"review_public_{c['id']}")
            photo_public = st.checkbox(t("photo_public"), value=old["photo_public"], key=f"photo_public_{c['id']}")
            sent = st.form_submit_button(t("review_send"), icon=":material/send:", type="primary", key=f"review_send_{c['id']}")
        if sent and face is None:
            st.warning(t("review_rate_first"))
        elif sent:
            api("PUT", f"/courses/{c['id']}/review", json={"rating": face + 1, "text": text, "public": public, "photo_public": public and photo_public, "lang": ss.lang})
            remarks_waiting.clear()
            if photo is not None and not send_photo(c["id"], photo):
                return
            ss[changing] = False
            st.rerun()


def send_photo(course_id: str, photo) -> bool:
    """The server checks the file and makes a new picture of it. Says why when it refuses."""
    with st.spinner(t("photo_sending")):
        try:
            r = httpx.request("PUT", f"{API_URL}/courses/{course_id}/review/photo", timeout=120, headers=account_headers(),
                              files={"file": ("photo", photo.getvalue(), "application/octet-stream")})
        except httpx.HTTPError:
            st.error(t("backend_down"))
            return False
    if r.status_code != 200:
        st.error(t({413: "photo_too_large", 422: "photo_bad", 429: "photo_too_many"}.get(r.status_code, "photo_failed")))
        return False
    return True


def remark_form(c: dict, step: int) -> None:
    """For a learner who is stuck: a few words on this step, sent to the administrator."""
    key = f"{c['id']}_{step}"
    with st.expander(t("remark"), icon=":material/help:"):
        with st.form(f"remark_form_{key}", border=False, clear_on_submit=True):
            reason = st.pills(t("remark_reason"), ("instructions", "colours", "picture", "other"), format_func=lambda k: t(f"remark_{k}"), key=f"reason_{key}")
            text = st.text_area(t("remark_text"), placeholder=t("remark_hint"), max_chars=1000, key=f"remark_text_{key}").strip()
            if ss.account:
                st.caption(t("remark_privacy"))
            sent = st.form_submit_button(t("remark_send"), icon=":material/send:")
        if sent and not text:
            st.warning(t("remark_empty"))
        elif sent:
            api("POST", f"/courses/{c['id']}/feedback", json={"step": step, "reason": reason or "other", "text": text, "lang": ss.lang})
            remarks_waiting.clear()
            st.success(t("remark_sent"))


def start_course(artwork_id: str, materials: dict, reuse_pictures: bool = True) -> None:
    course = api("POST", "/courses", json={"artwork_id": artwork_id, "materials": materials, "reuse_pictures": reuse_pictures})
    ss.course_id, ss.step = course["id"], 1
    go("course")


def page_materials() -> None:
    """Choose the materials of a painting of the bank, or change those of a tutorial and generate it again."""
    drips([])
    st.title(t("materials_title"))
    materials = materials_form()
    if materials is None:
        st.warning(t("need_paint_brush"))
    allowed = quota_allows()
    again = bool(ss.course_id) and st.toggle(t("redo_pictures"), help=t("redo_pictures_help"))
    with st.container(horizontal=True):
        if st.button(t("back"), icon=":material/arrow_back:"):
            go("course" if ss.course_id else "create")
        if st.button(t("create_course"), type="primary", icon=":material/auto_awesome:", disabled=materials is None or not allowed):
            ss.materials = materials
            start_course(ss.artwork["id"], materials, reuse_pictures=not again)


def materials_form() -> dict | None:
    """Level, paints and brushes, already filled in. None when no paint or no brush is chosen."""
    prev = ss.materials or {}

    level = st.segmented_control(
        t("your_level"), ["beginner", "intermediate"], format_func=t,
        default=prev.get("level", "beginner"), key="level",
    ) or "beginner"

    st.subheader(t("your_paints"))
    chosen = paints_form(prev.get("pigment_ids"))

    st.subheader(t("your_brushes"))
    owned_prev = prev.get("brush_ids", ["flat", "round", "detail"])
    brush_ids: list[str] = []
    for col, b in zip(st.columns(5), brushes()):
        with col:
            # Decorative: the shape is described in words just below.
            st.image(brush_svg(b["id"]), width="stretch", alt="")
            if st.checkbox(brush_name(b["id"], b["name"], ss.lang), value=b["id"] in owned_prev, key=f"brush_{b['id']}"):
                brush_ids.append(b["id"])
            st.caption(brush_shape(b["id"], ss.lang))

    if not chosen or not brush_ids:
        return None
    return {"level": level, "pigment_ids": chosen, "brush_ids": brush_ids, "language": ss.lang}


def paints_form(before: list[str] | None) -> list[str]:
    pigs = pigments()
    selected_prev = set(before or [p["id"] for p in pigs if p["default"]])
    chosen: list[str] = []
    for title, group in ((t("basic_palette"), [p for p in pigs if p["default"]]),
                         (t("extra_tubes"), [p for p in pigs if not p["default"]])):
        st.markdown(f'<span class="muted">{html.escape(title)}</span>', unsafe_allow_html=True)
        cols = st.columns(5)
        for i, p in enumerate(group):
            with cols[i % 5]:
                st.markdown(f'<div class="chip">{dab(p["display_hex"], i)}</div>', unsafe_allow_html=True)
                if st.checkbox(pigment_name(p["id"], p["name"], ss.lang), value=p["id"] in selected_prev, key=f"pig_{p['id']}"):
                    chosen.append(p["id"])
    st.markdown(f"**{t('selected')}** " + "".join(
        swatch(p["display_hex"], pigment_name(p["id"], p["name"], ss.lang)) for p in pigs if p["id"] in chosen),
        unsafe_allow_html=True)

    return chosen


def analysis_details(a: dict) -> None:
    """Everything the analysis found, for the curious: hidden by default."""
    one, two = st.columns(2, gap="large")
    with one:
        st.markdown(f"**{t('suggested_order')}**")
        st.markdown("\n".join(f"{i}. {o}" for i, o in enumerate(a["painting_order"], 1)))
        st.markdown(f"**{t('techniques')}**")
        st.markdown("\n".join(f"- {x}" for x in a["techniques"]))
    with two:
        for key, field in (("composition", "composition"), ("background", "background"), ("middle_ground", "middle_ground"),
                           ("foreground", "foreground"), ("light", "lighting"), ("shadows", "shadows"),
                           ("harmony", "color_relationships")):
            st.markdown(f"**{t(key)}** — {a[field]}")
    if a.get("observations"):
        st.markdown(f"**{t('seen_vs_interpreted')}**")
        for o in a["observations"]:
            label = t("seen") if o["certainty"] == "observed" else t("interpreted")
            st.markdown(f"- **{label}** — {o['text']}")
    st.markdown(f"**{t('main_colours')}**")
    st.html("".join(swatch(c["hex"], f'{c["name"]} · {where(c["where"])}') for c in a["dominant_colors"]))


# The backend announces four phases (study, mixes, pictures, writing). The bar creeps inside each one.
COURSE_PHASES = ((0.0, 0.05), (0.05, 0.2), (0.2, 0.25), (0.25, 0.65), (0.65, 0.97))


def phases_html(phase: int) -> str:
    items = []
    for i in range(1, 5):
        cls, state = ("past", "phase_done") if i < phase else ("now", "phase_now") if i == phase else ("", "phase_next")
        current = ' aria-current="step"' if i == phase else ""
        items.append(f'<li class="{cls}"{current}><b aria-label="{html.escape(t(state))}">{"✓" if i < phase else i}</b>'
                     f'{html.escape(t(f"phase_{i}"))}</li>')
    return f'<ol class="phases">{"".join(items)}</ol>'


def colours_scene(c: dict) -> str:
    mixes = [{"name": m["target_name"], "hex": m["target_hex"],
              "parts": [{"name": pigment_name(p["pigment_id"], p["name"], ss.lang), "hex": p["display_hex"], "parts": p["parts"]}
                        for p in m["components"]]}
             for m in c["palette_mixes"].values() if m["components"]]
    return mixes_scene(mixes, c.get("techniques_preview", []), t("colour_word"), t("technique_word")) if mixes else ""


def wait_for_course(course_id: str) -> dict:
    """Until the tutorial is ready: the learner's painting builds up in 3D acrylic while it is studied,
    then its colours splash and mix, with a few techniques."""
    c = api("GET", f"/courses/{course_id}", params={"lang": ss.lang})
    if c["status"] in ("done", "failed"):
        return c
    page = st.empty()
    with page.container():
        title, scene, steps, bar = st.empty(), st.empty(), st.empty(), st.empty()

        def heading(lead: str) -> None:
            title.html(f'<div class="center"><h1>{html.escape(t("loading_title"))}</h1><p>{html.escape(t(lead))}</p></div>')

        heading("loading_lead")
        scene.iframe(paint_scene(fetch_bytes(f"/artworks/{c['artwork_id']}/image")), height=440, tab_index=-1,
                     alt=t("alt_paint_scene"))
        shown, since, mixing = -1, time.monotonic(), False
        while c["status"] not in ("done", "failed"):
            phase = max(1, c.get("phase", 0))
            if phase != shown:
                shown, since = phase, time.monotonic()
                steps.html(phases_html(phase))
            if not mixing and (colours := colours_scene(c)):
                mixing = True
                heading("loading_mixes")
                scene.iframe(colours, height=440, tab_index=-1, alt=t("alt_mixes_scene"))
            lo, hi = COURSE_PHASES[phase]
            bar.progress(lo + (hi - lo) * (1 - math.exp(-(time.monotonic() - since) / 40)))
            time.sleep(1.0)
            c = api("GET", f"/courses/{course_id}", params={"lang": ss.lang})
        if c["status"] == "done":
            steps.html(phases_html(5))
            bar.progress(1.0)
            time.sleep(0.8)
    page.empty()
    return c


def mix_row(mixes: list[tuple[dict, dict]]) -> None:
    """The mixes of a step side by side, on as many equal columns as fit (they stack on a phone)."""
    per_row = 3 if len(mixes) in (3, 5, 6) else 4 if len(mixes) > 3 else 2
    for start in range(0, len(mixes), per_row):
        for i, (col, m) in enumerate(zip(st.columns(per_row), mixes[start:start + per_row], strict=False), start):
            with col, st.container(key=f"mix_{i}", height="stretch"):
                mix_card(*m)


def dose_html(m: dict, colour: dict) -> str:
    """What the amounts are for, then each paint with a dab that grows with the amount."""
    most = max(colour["volumes"], default=1)
    lines = "".join(f'<li style="--k:{max(.3, (ml / most) ** (1 / 3)):.2f}"><span>{dab(p["display_hex"])}</span>{html.escape(text)}</li>'
                    for p, text, ml in zip(m["components"], colour["amounts"], colour["volumes"], strict=True))
    return f'<div class="dose"><b>{html.escape(colour["scope"])}</b><ul>{lines}</ul></div>' if lines else ""


def mix_card(m: dict, colour: dict) -> None:
    """A colour used for the first time shows how much to prepare; later on, the pot is ready."""
    conf = t(f"conf_{m['confidence']}")
    name = f'<span class="swatch big">{dab(m["target_hex"])}<span>{number(colour["number"], m["target_hex"])} {html.escape(m["target_name"].capitalize())}</span></span>'
    pill = f'<span class="pill{" olive" if m["confidence"] == "high" else ""}">{conf}</span><br>' if colour["first"] or not m["components"] else ""
    dose, reuse = dose_html(m, colour), f'<p class="reuse">{html.escape(colour["reuse"])}</p>'
    st.html(f'<div>{name}{pill}{dose if colour["first"] else ""}{reuse}</div>')
    with st.expander(t("adjust")):
        if not colour["first"]:
            st.html(dose)
        if len(m["components"]) != 1:
            st.markdown(f"**{t('exact_parts')}:** {m['proportions']}")
            if m["components"]:
                st.caption(t("exact_parts_help"))
        st.markdown(f"**{t('lighter')}:** {m['how_to_lighten']}\n\n**{t('darker')}:** {m['how_to_darken']}\n\n"
                    f"**{t('warmer_cooler')}:** {m['warm_cool']}\n\n**{t('less_vivid')}:** {m['reduce_saturation']}")
        for n in m["notes"]:
            st.caption("• " + n)


def course_pdf(course_id: str, file: str = "export", **options: str):
    """Deferred download: the PDF is only built when the button is clicked."""
    headers, lang = account_headers(), ss.lang  # read now: the click runs build() outside the visitor's session

    def build() -> bytes:
        r = httpx.get(f"{API_URL}/courses/{course_id}/{file}.pdf", params={"lang": lang, **options}, timeout=120, headers=headers)
        r.raise_for_status()
        return r.content
    return build


def save_progress(c: dict, step: int, done: set[int]) -> None:
    api("PUT", f"/courses/{c['id']}/progress", json={"current_step": step, "completed_steps": sorted(done)})


def start_painting(c: dict) -> None:
    save_progress(c, 1, set())  # now in "my courses"
    ss.step, ss.overview = 1, False
    st.rerun()


def stop_dialog(c: dict) -> None:
    @st.dialog(t("stop_painting"))
    def ask() -> None:
        st.write(t("stop_text"))
        if st.button(t("stop_confirm"), type="primary"):
            api("DELETE", f"/courses/{c['id']}/progress")
            ss.step, ss.overview = 1, True
            st.rerun()

    ask()


def needed_html(c: dict) -> str:
    """What this painting really uses: the tubes of its mixes, the canvas, the brushes and the small tools of its steps."""
    m, steps = c["materials"], c["steps"]
    used = {k for s in steps for k in s["color_keys"]}
    tubes = {p["pigment_id"]: p for k, mix in c["palette_mixes"].items() if k in used for p in mix["components"]}
    order = {id_: i for i, id_ in enumerate(m["pigment_ids"])}
    paints = "".join(swatch(p["display_hex"], p["name"]) for id_, p in sorted(tubes.items(), key=lambda x: order.get(x[0], len(order))))
    painted = [s for s in steps if s.get("stage_position") != -1]  # the drawing is made with a pencil
    tools = [t("pencil"), *([t("need_transfer")] if c.get("tracing") else []), *(t("tool_" + x) for x in dict.fromkeys(x for s in steps for x in s.get("tools") or [])),
             t("need_palette"), t("need_water")]

    def pills(names) -> str:
        return "".join(f'<span class="pill">{html.escape(x)}</span>' for x in names)

    rows = ((t("need_paints"), paints), (t("need_canvas"), pills([f"{m['canvas_width_cm']:g} × {m['canvas_height_cm']:g} cm"])),
            (t("need_brushes"), pills(dict.fromkeys(brush_name(s["brush_id"], s["brush_name"], ss.lang) for s in painted))), (t("need_tools"), pills(tools)))
    return '<div class="card needs">' + "".join(f"<div><b>{html.escape(label)}</b><div>{items}</div></div>" for label, items in rows if items) + "</div>"


def steps_overview(c: dict, done: set[int]) -> None:
    """What to gather, then every step at a glance: the pictures in order, each with its title."""
    st.header(t("needs"))
    st.html(needed_html(c))
    st.header(t("all_steps"))
    st.markdown(t("all_steps_lead"))
    upright = c["materials"]["canvas_height_cm"] > 1.2 * c["materials"]["canvas_width_cm"]
    per_row = 4 if upright else 3
    steps = c["steps"]
    for start in range(0, len(steps), per_row):
        for col, s in zip(st.columns(per_row, gap="medium"), steps[start:start + per_row], strict=False):
            with col, st.container(key=f"tile_step_{s['number']}", height="stretch"):
                if s["stage_image"]:
                    st.image(small_picture(f"/courses/{c['id']}/files/{s['stage_image']}", ss.account["id"] if ss.account else None), width="stretch", alt=t("alt_stage", n=s["number"]))
                st.html(f'<div class="tile"><b>{"✓ " if s["number"] in done else ""}{s["number"]}. {html.escape(s["title"])}</b></div>')
                if st.button(t("see_step", i=s["number"]), key=f"see_step_{s['number']}", width="stretch"):
                    ss.step, ss.overview = s["number"], False
                    st.rerun()


def step_picture(c: dict, s: dict) -> None:
    """The picture of the step, with the numbers of its colours unless the painter hides them."""
    picture = fetch_bytes(f"/courses/{c['id']}/files/{s['stage_image']}")
    places = api("GET", f"/courses/{c['id']}/markers", params={"step": s["number"]}) if s["colours"] else []
    shown = bool(places) and ss.get("show_numbers", True)
    if shown:
        picture = numbered_picture(picture, tuple((m["number"], c["palette_mixes"][m["key"]]["target_hex"], m["x"], m["y"]) for m in places))
    with st.container(key="canvas"):
        st.image(picture, width="stretch", alt=t("alt_stage", n=s["number"]))
    if places:
        st.toggle(t("show_numbers"), value=True, key="show_numbers", persist_state="session")
    elif s["colours"]:
        st.caption(t("numbers_none"))


def instructions_html(c: dict, s: dict) -> str:
    """What to do, with the number of each colour right after its name."""
    hexes = {x["number"]: c["palette_mixes"][x["key"]]["target_hex"] for x in s["colours"]}
    lines = ("".join(html.escape(text) + (f" {number(n, hexes[n])}" if n else "") for text, n in parts) for parts in s["numbered_instructions"])
    return f'<ul class="do-list">{"".join(f"<li>{line}</li>" for line in lines)}</ul>'


def publication_bar(c: dict) -> None:
    """Draft or in the gallery, for the administrator who made the tutorial."""
    card_ = c["published"]
    if c["generated_by"].get("unfinished"):
        st.warning(t("unfinished"), icon=":material/imagesearch_roller:")
        return
    with st.container(horizontal=True, vertical_alignment="center", key="publication"):
        if card_:
            st.html(f'<span class="pill olive">{t("in_gallery_free" if card_["free"] else "in_gallery")}</span>')
        else:
            st.html(f'<span class="pill">{t("draft_only_you")}</span>')
        if st.button(t("publish_edit") if card_ else t("publish"), icon=":material/public:", type="secondary" if card_ else "primary"):
            publish_dialog(api("GET", f"/courses/{c['id']}"))  # as written: the card keeps its original title
        if card_ and st.button(t("withdraw"), icon=":material/visibility_off:", type="tertiary"):
            api("DELETE", f"/courses/{c['id']}/publication")
            st.rerun()


def publish_dialog(c: dict) -> None:
    @st.dialog(t("publish"))
    def ask() -> None:
        source, card_ = api("GET", f"/artworks/{c['artwork_id']}")["source"], c["published"] or {}
        lang = c["materials"]["language"]
        title = st.text_input(t("publish_title"), value=card_.get("title") or (source or {}).get(f"title_{lang}") or c["analysis"]["subject"], max_chars=120)
        artist, rights = "", True
        if source:
            st.caption(f"{byline(source)} · {source['credit']}")
        else:
            artist = st.text_input(t("publish_artist"), value=card_.get("artist", ""), max_chars=120)
            rights = st.checkbox(t("publish_rights"), value=bool(card_))
        free = st.toggle(t("publish_free"), value=card_.get("free", True), help=t("publish_free_help"))
        if st.button(t("publish_confirm"), type="primary", disabled=not title.strip() or not rights):
            api("POST", f"/courses/{c['id']}/publication",
                json={"title": title, "free": free, "artist": artist, "rights_confirmed": rights})
            st.rerun()

    ask()


def print_choice(c: dict) -> None:
    """The finished painting alone, in the size of an ordinary frame."""
    with st.popover(t("print"), icon=":material/imagesmode:"):
        st.markdown(t("print_lead"))
        size = st.segmented_control(t("print_size"), ["13x18", "a4", "30x40"], default="a4", required=True, format_func=lambda x: t(f"print_{x}"), key="print_size")
        st.download_button(t("print_download"), data=course_pdf(c["id"], "print", size=size), file_name=f"{t('print_file')}-{size}-{c['id'][:8]}.pdf",
                           mime="application/pdf", icon=":material/download:", type="primary", on_click="ignore")
        st.caption(t("print_help"))


def page_course() -> None:
    c = wait_for_course(ss.course_id)
    mine = c["owner"] is not None or ss.account is None  # otherwise a learner in a tutorial of the gallery
    if c["status"] == "failed":
        st.error(c["status_message"])
        if st.button(t("try_again"), type="primary"):
            course = api("POST", "/courses", json={"artwork_id": c["artwork_id"], "materials": c["materials"]})
            ss.course_id = course["id"]
            st.rerun()
        return
    # Courses follow the language switch: offline courses are rewritten (same images and progress);
    # AI-written ones cannot be translated without the AI, so we say so.
    if mine and (c.get("analysis") or {}).get("source") == "mock":
        checked = f"lang_ok_{c['id']}_{ss.lang}"
        if not ss.get(checked):  # once per course and language; the backend skips up-to-date courses
            c = api("POST", f"/courses/{c['id']}/language", json={"language": ss.lang})
            ss[checked] = True
    elif c["materials"].get("language", "en") != ss.lang:
        st.info(t("course_other_language" if mine else "course_one_language"), icon=":material/translate:")
    steps = c["steps"]
    n = len(steps)
    progress = api("GET", f"/courses/{c['id']}/progress")
    ss.step = max(1, min(ss.step, n))
    s = steps[ss.step - 1]
    done = set(progress["completed_steps"])

    drips([a["hex"] for a in c["analysis"]["dominant_colors"]], splash=False)
    # Looking at a tutorial records nothing: a painting starts when the painter says so.
    started = progress["started"]
    if ss.get("overview_of") != c["id"]:
        ss.overview_of, ss.overview = c["id"], not started
    with st.container(horizontal=True):
        if not ss.overview and st.button(t("back_steps"), icon=":material/arrow_back:", key="back_steps"):
            ss.overview = True
            st.rerun()
        if st.button(t("back_gallery"), icon=":material/arrow_back:" if ss.overview else ":material/gallery_thumbnail:", key="back_gallery"):
            go("home")
    st.title(course_title(c))
    if card_ := c["published"]:
        st.caption(byline(card_))
    if mine and ss.account and is_admin():
        publication_bar(c)
    with st.container(horizontal=True):
        st.download_button(
            t("download_pdf"), data=course_pdf(c["id"]), file_name=f"{t('course').lower()}-{c['id'][:8]}.pdf",
            mime="application/pdf", icon=":material/print:", on_click="ignore", help=t("pdf_help"), key="get_pdf",
        )
        if c.get("tracing"):
            st.download_button(
                t("download_tracing"), data=course_pdf(c["id"], "tracing"), file_name=f"{t('download_tracing').split(' (')[0].lower().replace(' ', '-')}-{c['id'][:8]}.pdf",
                mime="application/pdf", icon=":material/draw:", on_click="ignore", help=t("tracing_help"), key="get_tracing")
        print_choice(c)
        if st.button(t("review_open"), icon=":material/add_a_photo:", key="review_open"):
            go("review")
    if started:
        st.progress(len(done) / n, text=t("progress", done=len(done), n=n))
    else:
        with st.container(horizontal=True, vertical_alignment="center", key="looking"):
            st.markdown(t("looking"))
            if st.button(t("start_painting"), type="primary", icon=":material/brush:", key="start_top"):
                start_painting(c)

    def turn_to(step: int) -> None:
        ss.step, ss.overview = step, False
        if started:
            save_progress(c, step, done)
        st.rerun()

    with st.container(horizontal=True, vertical_alignment="bottom"):
        picked = st.segmented_control(
            t("step_of", i=ss.step, n=n), list(range(1, n + 1)), default=None if ss.overview else ss.step, key=f"nav_{c['id']}_{ss.step}_{ss.overview}",
            format_func=lambda i: f"✓ {i}" if i in done else str(i), label_visibility="collapsed" if ss.overview else "visible",
        )
        if not ss.overview:
            if st.button(t("previous"), icon=":material/arrow_back:", key="previous_top", disabled=ss.step == 1):
                turn_to(ss.step - 1)
            if st.button(t("next"), icon=":material/arrow_forward:", key="next_top", disabled=ss.step == n):
                turn_to(ss.step + 1)
    if picked and (ss.overview or picked != ss.step):
        turn_to(picked)
    if ss.overview:
        steps_overview(c, done)
        with st.expander(t("more_analysis"), icon=":material/search:"):
            analysis_details(c["analysis"])
        return

    # Large illustration first (what the canvas should look like), instructions beside it.
    upright = c["materials"]["canvas_height_cm"] > 1.2 * c["materials"]["canvas_width_cm"]
    drawn = c["generated_by"].get("reconstruction") == "drawn"
    left, right = st.columns([2, 3] if upright else [3, 2], gap="large")
    with left:
        tab1, tab2 = st.tabs([t("this_step"), t("original")])
        with tab1:
            if s["stage_image"]:
                step_picture(c, s)
            if parts := s.get("substeps"):
                st.subheader(t("picture_by_picture"))
                with st.container(key="substeps"):
                    for k, (col, p) in enumerate(zip(st.columns(len(parts)), parts), 1):
                        col.image(fetch_bytes(f"/courses/{c['id']}/files/{p['image']}"), width="stretch",
                                  alt=t("alt_substep", k=k, text=p["text"]))
                        col.markdown(f"**{k}.** {p['text']}")
            if s.get("stage_source") == "mock_reconstruction":
                st.warning(t("preview_warning"), icon=":material/info:")
            elif s.get("stage_position") == -1 and not drawn:
                st.caption(t("sketch_caption"))
            st.caption(c["reconstruction_disclaimer"] if drawn else t("disclaimer"))
        with tab2:
            st.image(fetch_bytes(f"/courses/{c['id']}/original"), width="stretch", alt=t("alt_original"))
            if (card_ or {}).get("credit"):
                st.caption(f"{card_['credit']} · [{t('museum_page')}]({card_['url']})")
    with right:
        eyebrow(t("step_of", i=s["number"], n=n))
        st.header(s["title"])
        drawing = s.get("stage_position") == -1  # the composition is drawn, not painted
        b_name = t("pencil") if drawing else brush_name(s["brush_id"], s["brush_name"], ss.lang)
        if not drawing and (svg := brush_svg(s["brush_id"])):
            st.image(svg, width=110, alt=brush_shape(s["brush_id"], ss.lang))
        tools = "".join(f'<span class="pill olive">{html.escape(t("tool_" + x))}</span>' for x in s.get("tools") or [])
        st.markdown(f'<span class="pill olive">{html.escape(b_name)}</span>{tools}'
                    f'<span class="pill">{html.escape(s["technique"])}</span>', unsafe_allow_html=True)
        st.markdown(s["objective"])
        st.caption(f":material/location_on: {s['area']}")
        st.subheader(t("what_to_do"))
        st.html(instructions_html(c, s))
    if mixes := [(c["palette_mixes"][x["key"]], x) for x in s["colours"]]:
        st.subheader(t("colours_to_mix"))
        st.caption(t("mixes_lead"))
        mix_row(mixes)
    card((t("you_should_see"), s["expected_result"]))
    if s.get("wait"):
        st.markdown(f":material/{'water_drop' if s['wait'] == 'wet' else 'hourglass_top'}: {t('wait_' + s['wait'])}")
    with st.expander(t("tips"), icon=":material/lightbulb:"):
        st.markdown(f"**{t('drying')}** — {s['drying_advice']}")
        if s["common_mistakes"]:
            st.markdown(f"**{t('mistakes')}**")
            st.markdown("\n".join(f"- {m}" for m in s["common_mistakes"]))

    if c.get("collection", "masters") == "masters":
        remark_form(c, s["number"])

    if started:
        is_done = st.checkbox(t("finished_step"), value=s["number"] in done, key=f"done_{c['id']}_{s['number']}")
        if is_done != (s["number"] in done):
            save_progress(c, ss.step, (done | {s["number"]}) if is_done else (done - {s["number"]}))
            st.rerun()
    if len(done) == n:
        review_form(c)
    elif ss.step == n:
        finish_painting(c)

    with st.container(horizontal=True):
        if st.button(t("previous"), icon=":material/arrow_back:", disabled=ss.step == 1):
            turn_to(ss.step - 1)
        if st.button(t("next"), icon=":material/arrow_forward:", type="primary", disabled=ss.step == n):
            turn_to(ss.step + 1)
        if not (mine and drawn) and st.button(t("change_paints" if mine else "change_my_paints"), icon=":material/palette:"):
            ss.materials = c["materials"]
            go("materials" if mine else "paints")
        if started and st.button(t("stop_painting"), icon=":material/close:", type="tertiary"):
            stop_dialog(c)
    with st.expander(t("more_analysis"), icon=":material/search:"):
        analysis_details(c["analysis"])


if (ss.page in ("materials", "course", "review") and not ss.artwork or ss.page in ("account", "paints") and not ss.account
        or ss.page in ("materials", "create", "supplies", "remarks", "ranking") and not is_admin()):
    ss.page = "home"
# On a page change, clear the previous page first: otherwise its faded content stays below the new one
# for as long as the new page is busy (tutorial being generated).
body = st.empty()
if ss.get("shown_page") != ss.page:
    ss.shown_page = ss.page
    body.empty()
    time.sleep(0.1)
with body.container():
    {"home": page_gallery, "works": page_works, "ranking": page_ranking, "materials": page_materials, "course": page_course, "review": page_review, "account": page_account,
     "create": page_create, "paints": page_paints, "supplies": page_supplies, "remarks": lambda: (page_remarks(), page_reviews())}[ss.page]()
page_footer()

# Last, because each one can take a second on a server that has just started: the page never waits for them.
rules = []
for c in courses:
    rules.append(f'.st-key-open_{c["id"]} button::before {{ background-image: url("{thumbnail(c["id"], ss.account["id"] if ss.account else None)}"); }}')
    history_pictures.html(f"<style>{' '.join(rules)}</style>")
