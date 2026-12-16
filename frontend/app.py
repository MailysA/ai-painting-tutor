"""AI Painting Tutor — Streamlit frontend. Talks to the FastAPI backend only."""

from __future__ import annotations

import html
import os
import time

import httpx
import streamlit as st
from dotenv import dotenv_values

from i18n import LANGS, brush_name, pigment_name, t as _t

API_URL = os.environ.get("API_URL", "http://localhost:8000")
API_ACCESS_TOKEN = os.environ.get("API_ACCESS_TOKEN") or dotenv_values(".env").get("API_ACCESS_TOKEN", "")
API_HEADERS = {"Authorization": f"Bearer {API_ACCESS_TOKEN}"} if API_ACCESS_TOKEN else {}

st.set_page_config(page_title="AI Painting Tutor", page_icon="🎨", layout="wide")

# Colours, fonts and widgets come from .streamlit/config.toml (locked light theme).
# This CSS only styles our own HTML snippets (cards, swatches, pills), with explicit colours so
# they stay readable whatever the browser does.
OLIVE_TEXT, CHARCOAL, SAND, MUTED = "#4F5B2A", "#2B2A27", "#EAE2D0", "#5E594F"

st.html(
    f"""
<style>
  .eyebrow {{ text-transform: uppercase; letter-spacing: 2px; font-size: 0.8rem; color: {OLIVE_TEXT}; font-weight: 700; }}
  .lead {{ font-size: 1.15rem; line-height: 1.6; max-width: 46rem; color: {CHARCOAL}; }}
  .card {{ background: #FFFDF8; color: {CHARCOAL}; border: 1px solid #D8CFBB; border-radius: 14px; padding: 1.2rem 1.4rem; margin-bottom: 1rem; }}
  .pill {{ display:inline-block; padding: 2px 10px; border-radius: 999px; background: {SAND}; color: {CHARCOAL}; font-size: 0.85rem; margin-right: 6px; }}
  .pill.olive {{ background: #5A6630; color: #FFFFFF; }}
  .swatch {{ display:inline-flex; align-items:center; gap:8px; margin: 4px 10px 4px 0; font-size: 0.95rem; color: {CHARCOAL}; }}
  .swatch i {{ width: 26px; height: 26px; border-radius: 50%; display:inline-block; border: 2px solid #fff; box-shadow: 0 0 0 1px #B9AE96; }}
  .swatch.big i {{ width: 44px; height: 44px; }}
  .chip {{ width: 100%; height: 46px; border-radius: 10px; border: 1px solid #B9AE96; }}
  .muted {{ color: {MUTED}; font-size: 0.95rem; }}
</style>
"""
)

# --------------------------------------------------------------------------- state

ss = st.session_state
ss.setdefault("page", "home")
ss.setdefault("artwork", None)
ss.setdefault("course_id", None)
ss.setdefault("step", 1)
ss.setdefault("materials", None)
ss.setdefault("lang", "fr")


def t(key: str, **kwargs) -> str:
    return _t(key, ss.lang, **kwargs)


def go(page: str) -> None:
    ss.page = page
    st.rerun()


# --------------------------------------------------------------------------- API helpers


def api(method: str, path: str, **kwargs):
    try:
        headers = {**API_HEADERS, **kwargs.pop("headers", {})}
        r = httpx.request(method, f"{API_URL}{path}", timeout=300, headers=headers, **kwargs)
    except httpx.HTTPError:
        st.error(t("backend_down"))
        st.stop()
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", r.text)
        except ValueError:
            detail = r.text
        st.error(t("error", detail=detail))
        st.stop()
    return r.json()


@st.cache_data(show_spinner=False)
def fetch_bytes(path: str) -> bytes:
    return httpx.get(f"{API_URL}{path}", timeout=60, headers=API_HEADERS).content


@st.cache_data(show_spinner=False, ttl=600)
def pigments() -> list[dict]:
    return api("GET", "/knowledge/pigments")


@st.cache_data(show_spinner=False, ttl=600)
def brushes() -> list[dict]:
    return api("GET", "/knowledge/brushes")


def swatch(hex_: str, name: str, big: bool = False) -> str:
    return f'<span class="swatch{" big" if big else ""}"><i style="background:{hex_}"></i>{html.escape(name)}</span>'


def card(*rows: tuple[str, str]) -> None:
    """A cream card of 'Label — text' rows (text is escaped)."""
    inner = "<br><br>".join(f"<b>{html.escape(k)}</b> — {html.escape(v)}" for k, v in rows)
    st.markdown(f'<div class="card">{inner}</div>', unsafe_allow_html=True)


def eyebrow(text: str) -> None:
    st.markdown(f'<div class="eyebrow">{html.escape(text)}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- sidebar

with st.sidebar:
    ss.lang = st.segmented_control(
        f"{_t('language', 'fr')} / {_t('language', 'en')}", list(LANGS), format_func=LANGS.get,
        default=ss.lang, key="lang_switch",
    ) or ss.lang
    st.divider()
    st.subheader(t("my_courses"))
    courses = [c for c in api("GET", "/courses") if c["status"] == "done"]
    if not courses:
        st.caption(t("no_courses"))
    for c in courses[:12]:
        label = (c.get("analysis") or {}).get("subject", t("course"))[:40]
        if st.button(f"{label} · {c['created_at'][:10]}", key=f"open_{c['id']}", width="stretch"):
            ss.course_id = c["id"]
            ss.artwork = api("GET", f"/artworks/{c['artwork_id']}")
            ss.materials = c["materials"]
            ss.step = api("GET", f"/courses/{c['id']}/progress")["current_step"]
            go("course")
    st.divider()
    if st.button(t("new_painting"), icon=":material/add:", width="stretch"):
        ss.artwork, ss.course_id, ss.step = None, None, 1
        go("home")


# --------------------------------------------------------------------------- pages


def page_home() -> None:
    eyebrow(t("eyebrow_home"))
    st.title(t("home_title"))
    st.markdown(f'<p class="lead">{html.escape(t("home_lead"))}</p>', unsafe_allow_html=True)
    with st.container(border=True):
        st.subheader(f":material/upload: {t('upload_title')}")
        up = st.file_uploader(t("upload_label"), type=["png", "jpg", "jpeg", "webp"], help=t("upload_help"))
    if up is not None:
        key = f"{up.name}-{up.size}"
        if ss.get("uploaded_key") != key:
            with st.spinner(t("uploading")):
                ss.artwork = api("POST", "/artworks", files={"file": (up.name, up.getvalue(), up.type)})
            ss.uploaded_key = key
    if ss.artwork:
        st.image(fetch_bytes(f"/artworks/{ss.artwork['id']}/image"), width="stretch", alt=t("alt_uploaded"))
        if st.button(t("continue_materials"), type="primary", icon=":material/arrow_forward:"):
            go("materials")


def page_materials() -> None:
    eyebrow(t("eyebrow_materials"))
    st.title(t("materials_title"))
    st.caption(t("materials_caption"))
    prev = ss.materials or {}

    level = st.segmented_control(
        t("your_level"), ["beginner", "intermediate"], format_func=t,
        default=prev.get("level", "beginner"), key="level",
    ) or "beginner"

    st.subheader(t("your_paints"))
    pigs = pigments()
    selected_prev = set(prev.get("pigment_ids") or [p["id"] for p in pigs if p["default"]])
    chosen: list[str] = []
    for title, group in ((t("basic_palette"), [p for p in pigs if p["default"]]),
                         (t("extra_tubes"), [p for p in pigs if not p["default"]])):
        st.markdown(f'<span class="muted">{html.escape(title)}</span>', unsafe_allow_html=True)
        cols = st.columns(5)
        for i, p in enumerate(group):
            with cols[i % 5]:
                st.markdown(f'<div class="chip" style="background:{p["display_hex"]}"></div>', unsafe_allow_html=True)
                if st.checkbox(pigment_name(p["id"], p["name"], ss.lang), value=p["id"] in selected_prev, key=f"pig_{p['id']}"):
                    chosen.append(p["id"])
    st.markdown(f"**{t('selected')}** " + "".join(
        swatch(p["display_hex"], pigment_name(p["id"], p["name"], ss.lang)) for p in pigs if p["id"] in chosen),
        unsafe_allow_html=True)

    br = {b["id"]: brush_name(b["id"], b["name"], ss.lang) for b in brushes()}
    brush_ids = st.pills(t("your_brushes"), list(br), selection_mode="multi",
                         default=prev.get("brush_ids", ["flat", "round", "detail"]), format_func=br.get)

    st.subheader(t("your_canvas"))
    presets = {"30 × 40 cm": (30, 40), "40 × 50 cm": (40, 50), "50 × 70 cm": (50, 70), "custom": None}
    c1, c2, c3 = st.columns([2, 1, 1], vertical_alignment="bottom")
    preset = c1.selectbox(t("canvas_size"), list(presets), format_func=lambda k: t("custom") if k == "custom" else k)
    w0, h0 = presets[preset] or (prev.get("canvas_width_cm", 30), prev.get("canvas_height_cm", 40))
    w = c2.number_input(t("width_cm"), 10.0, 200.0, float(w0), disabled=preset != "custom")
    h = c3.number_input(t("height_cm"), 10.0, 200.0, float(h0), disabled=preset != "custom")

    ok = bool(chosen) and bool(brush_ids)
    if not ok:
        st.warning(t("need_paint_brush"))
    with st.container(horizontal=True):
        if st.button(t("back"), icon=":material/arrow_back:"):
            go("home")
        if st.button(t("study_painting"), type="primary", icon=":material/arrow_forward:", disabled=not ok):
            ss.materials = {"level": level, "pigment_ids": chosen, "brush_ids": list(brush_ids),
                            "canvas_width_cm": w, "canvas_height_cm": h, "language": ss.lang}
            go("analysis")


def page_analysis() -> None:
    eyebrow(t("eyebrow_analysis"))
    st.title(t("analysis_title"))
    ss.materials["language"] = ss.lang
    with st.spinner(t("studying")):
        a = api("POST", f"/artworks/{ss.artwork['id']}/analysis", json=ss.materials)
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.image(fetch_bytes(f"/artworks/{ss.artwork['id']}/image"), width="stretch", alt=t("alt_studied"))
        st.subheader(t("main_colours"))
        st.markdown("".join(swatch(c["hex"], f'{c["name"]} · {t(c["where"])}', big=True) + "<br>" for c in a["dominant_colors"]),
                    unsafe_allow_html=True)
    with right:
        st.subheader(a["subject"])
        st.markdown(f'<span class="pill olive">{t(a["difficulty"])}</span>'
                    + "".join(f'<span class="pill">{html.escape(x)}</span>' for x in a["techniques"][:5]),
                    unsafe_allow_html=True)
        st.write("")
        card((t("composition"), a["composition"]))
        card((t("background"), a["background"]), (t("middle_ground"), a["middle_ground"]), (t("foreground"), a["foreground"]))
        card((t("light"), a["lighting"]), (t("shadows"), a["shadows"]), (t("harmony"), a["color_relationships"]))
        st.subheader(t("suggested_order"))
        st.markdown("\n".join(f"{i}. {o}" for i, o in enumerate(a["painting_order"], 1)))
        if a.get("observations"):
            with st.expander(t("seen_vs_interpreted")):
                for o in a["observations"]:
                    label = t("seen") if o["certainty"] == "observed" else t("interpreted")
                    st.markdown(f"**{label}** — {o['text']}")
    with st.container(horizontal=True):
        if st.button(t("back_materials"), icon=":material/arrow_back:"):
            go("materials")
        if st.button(t("create_course"), type="primary", icon=":material/brush:"):
            course = api("POST", "/courses", json={"artwork_id": ss.artwork["id"], "materials": ss.materials})
            ss.course_id, ss.step = course["id"], 1
            go("course")


def wait_for_course(course_id: str) -> dict:
    box = st.empty()
    while True:
        c = api("GET", f"/courses/{course_id}")
        if c["status"] in ("done", "failed"):
            box.empty()
            return c
        box.info(c["status_message"] or t("preparing"), icon=":material/hourglass_top:")
        time.sleep(1.5)


def mix_card(m: dict) -> None:
    conf = t(f"conf_{m['confidence']}")
    parts = "".join(swatch(c["display_hex"], f'{pigment_name(c["pigment_id"], c["name"], ss.lang)} × {c["parts"]}')
                    for c in m["components"])
    st.markdown(
        f'<div class="card">{swatch(m["target_hex"], m["target_name"].capitalize(), big=True)}'
        f' <span class="pill{" olive" if m["confidence"] == "high" else ""}">{conf}</span><br>{parts}'
        f'<p style="margin-top:.6rem">{html.escape(m["proportions"])}</p></div>',
        unsafe_allow_html=True,
    )
    with st.expander(t("adjust", name=m["target_name"])):
        st.markdown(f"**{t('lighter')}:** {m['how_to_lighten']}\n\n**{t('darker')}:** {m['how_to_darken']}\n\n"
                    f"**{t('warmer_cooler')}:** {m['warm_cool']}\n\n**{t('less_vivid')}:** {m['reduce_saturation']}")
        for n in m["notes"]:
            st.caption("• " + n)


def course_pdf(course_id: str):
    """Deferred download: the PDF is only built when the button is clicked."""
    def build() -> bytes:
        r = httpx.get(f"{API_URL}/courses/{course_id}/export.pdf", timeout=120, headers=API_HEADERS)
        r.raise_for_status()
        return r.content
    return build


def save_progress(c: dict, step: int, done: set[int]) -> None:
    api("PUT", f"/courses/{c['id']}/progress", json={"current_step": step, "completed_steps": sorted(done)})


def page_course() -> None:
    c = wait_for_course(ss.course_id)
    if c["status"] == "failed":
        st.error(c["status_message"])
        if st.button(t("try_again"), type="primary"):
            course = api("POST", "/courses", json={"artwork_id": c["artwork_id"], "materials": c["materials"]})
            ss.course_id = course["id"]
            st.rerun()
        return
    # Courses follow the language switch: offline courses are rewritten (same images and progress);
    # AI-written ones cannot be translated without the AI, so we say so.
    if (c.get("analysis") or {}).get("source") == "mock":
        checked = f"lang_ok_{c['id']}_{ss.lang}"
        if not ss.get(checked):  # once per course and language; the backend skips up-to-date courses
            c = api("POST", f"/courses/{c['id']}/language", json={"language": ss.lang})
            ss[checked] = True
    elif c["materials"].get("language", "en") != ss.lang:
        st.info(t("course_other_language"), icon=":material/translate:")
    steps = c["steps"]
    n = len(steps)
    progress = api("GET", f"/courses/{c['id']}/progress")
    ss.step = max(1, min(ss.step, n))
    s = steps[ss.step - 1]
    done = set(progress["completed_steps"])

    eyebrow(t("eyebrow_course"))
    st.title(c["analysis"]["subject"])
    st.download_button(
        t("download_pdf"), data=course_pdf(c["id"]), file_name=f"{t('course').lower()}-{c['id'][:8]}.pdf",
        mime="application/pdf", icon=":material/print:", on_click="ignore", help=t("pdf_help"),
    )
    st.progress(len(done) / n, text=t("progress", done=len(done), n=n))

    picked = st.segmented_control(
        t("step_of", i=ss.step, n=n), list(range(1, n + 1)), default=ss.step, key=f"nav_{c['id']}_{ss.step}",
        format_func=lambda i: f"✓ {i}" if i in done else str(i),
    )
    if picked and picked != ss.step:
        ss.step = picked
        save_progress(c, picked, done)
        st.rerun()

    # Large illustration first (what the canvas should look like), instructions beside it.
    left, right = st.columns([3, 2], gap="large")
    with left:
        tab1, tab2 = st.tabs([t("this_step"), t("original")])
        with tab1:
            if s["stage_image"]:
                st.image(fetch_bytes(f"/courses/{c['id']}/files/{s['stage_image']}"), width="stretch",
                         alt=t("alt_stage", n=s["number"]))
            if s.get("stage_source") == "mock_reconstruction":
                st.warning(t("preview_warning"), icon=":material/info:")
            st.caption(t("disclaimer"))
        with tab2:
            st.image(fetch_bytes(f"/artworks/{c['artwork_id']}/image"), width="stretch", alt=t("alt_original"))
    with right:
        eyebrow(t("step_of", i=s["number"], n=n))
        st.header(s["title"])
        b_name = brush_name(s["brush_id"], s["brush_name"], ss.lang)
        st.markdown(f'<span class="pill olive">{html.escape(b_name)}</span>'
                    f'<span class="pill">{html.escape(s["technique"])}</span>', unsafe_allow_html=True)
        st.write("")
        card((t("goal"), s["objective"]), (t("where"), s["area"]))
        st.subheader(t("what_to_do"))
        st.markdown("\n".join(f"{i}. {x}" for i, x in enumerate(s["instructions"], 1)))
        if s["color_keys"]:
            st.subheader(t("colours_to_mix"))
            for k in s["color_keys"]:
                if k in c["palette_mixes"]:
                    mix_card(c["palette_mixes"][k])
        card((t("you_should_see"), s["expected_result"]), (t("drying"), s["drying_advice"]))
        if s["common_mistakes"]:
            with st.expander(t("mistakes")):
                st.markdown("\n".join(f"- {m}" for m in s["common_mistakes"]))

        is_done = st.checkbox(t("finished_step"), value=s["number"] in done, key=f"done_{c['id']}_{s['number']}")
        if is_done != (s["number"] in done):
            save_progress(c, ss.step, (done | {s["number"]}) if is_done else (done - {s["number"]}))
            st.rerun()

        with st.container(horizontal=True):
            if st.button(t("previous"), icon=":material/arrow_back:", disabled=ss.step == 1):
                ss.step -= 1
                save_progress(c, ss.step, done)
                st.rerun()
            if st.button(t("next"), icon=":material/arrow_forward:", type="primary", disabled=ss.step == n):
                ss.step += 1
                save_progress(c, ss.step, done)
                st.rerun()
            if st.button(t("change_paints"), icon=":material/palette:"):
                ss.materials = c["materials"]
                go("materials")


if ss.page != "home" and not ss.artwork:
    ss.page = "home"
{"home": page_home, "materials": page_materials, "analysis": page_analysis, "course": page_course}[ss.page]()
