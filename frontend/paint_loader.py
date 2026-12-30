"""Waiting scenes in thick 3D acrylic (WebGL): the learner's painting building up, then the colours
of the future tutorial splashing and mixing, with a few techniques."""

from __future__ import annotations

import base64
import io
import json
import re
from pathlib import Path

from PIL import Image

_TEMPLATE = Path(__file__).with_name("paint_loader.html")
_DRIPS = Path(__file__).with_name("paint_drips.html")
_TOUCH = Path(__file__).with_name("paint_touch.js")
_MIXES = Path(__file__).with_name("paint_mixes.html")


def paint_scene(image: bytes, max_side: int = 860) -> str:
    """HTML page for st.iframe. The picture is re-encoded here, so no user content reaches the page as text."""
    img = Image.open(io.BytesIO(image)).convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    return _TEMPLATE.read_text(encoding="utf-8").replace("__IMAGE__", uri)


def mixes_scene(mixes: list[dict], techniques: list[dict], colour_word: str, technique_word: str) -> str:
    """mixes: {name, hex, parts: [{name, hex, parts}]}; techniques: {id, name, tip}.
    Names may come from the AI: "<" is escaped so that no text can close the script tag, and the
    page only ever inserts them as plain text."""
    data = {"mixes": mixes, "techniques": techniques, "text": {"colour": colour_word, "technique": technique_word}}
    blob = json.dumps(data, ensure_ascii=True).replace("<", "\\u003c")
    return _MIXES.read_text(encoding="utf-8").replace("__DATA__", blob)


# Ultramarine, vermilion, warm yellow, emerald, pale rose, cream.
STUDIO_COLOURS = ["#2236B0", "#E5391E", "#F5B31B", "#0B7A5E", "#F2B0BC", "#FBF3E4", "#10194F"]


def _hex_only(colours: list[str] | None) -> list[str]:
    return [c for c in colours or [] if re.fullmatch(r"#[0-9A-Fa-f]{6}", c)] or STUDIO_COLOURS


def drips_scene(colours: list[str] | None = None, room_for_title: bool = False, short: bool = False) -> str:
    """Glossy paint running down from the top edge, over a transparent page. With room_for_title it stays short
    on the left and runs very low on the right (short: nowhere, pictures hang there); otherwise it only runs low in the margins of the page."""
    data = {"colors": _hex_only(colours), "unit": 680 if room_for_title else 250, "layout": "title" if room_for_title else "margins", "short": short}
    return _DRIPS.read_text(encoding="utf-8").replace("__DATA__", json.dumps(data))


def touch_script(colours: list[str] | None = None, splash: bool = True) -> str:
    """For st.html(..., unsafe_allow_javascript=True): splashes under the mouse, in the same colours, unless
    splash is False (the running paint still follows the mouse). Only
    checked colours are inserted, nothing written by a person or an AI."""
    return f"<script>window.paintColours = {json.dumps(_hex_only(colours))}; window.paintSplash = {json.dumps(splash)};\n{_TOUCH.read_text(encoding='utf-8')}</script>"
