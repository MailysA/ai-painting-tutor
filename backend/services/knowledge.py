"""Loads the static knowledge base (pigments, brushes, recipes, techniques)."""

import json
from functools import lru_cache
from pathlib import Path

from backend.config import get_settings
from backend.schemas.account import Plan
from backend.schemas.materials import Brush, Pigment


def _load(name: str, knowledge_dir: Path | None = None) -> dict:
    path = (knowledge_dir or get_settings().knowledge_dir) / name
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache
def pigments() -> dict[str, Pigment]:
    return {p["id"]: Pigment(**p) for p in _load("acrylic_pigments.json")["pigments"]}


@lru_cache
def complements() -> dict[str, list[str]]:
    return _load("acrylic_pigments.json")["complements"]


@lru_cache
def brushes() -> dict[str, Brush]:
    return {b["id"]: Brush(**b) for b in _load("brush_techniques.json")["brushes"]}


@lru_cache
def recipes() -> dict:
    return _load("mixing_recipes.json")["families"]


@lru_cache
def methods() -> dict:
    return _load("acrylic_methods.json")


@lru_cache
def landscape_bank() -> list[dict]:
    return _load("landscape_bank.json")


def plans() -> dict[str, Plan]:
    return {p["id"]: Plan(**p) for p in _load("plans.json")}


@lru_cache
def landscape() -> dict:
    """Know-how cards: how to paint each element of a landscape, per level (knowledge/landscape_cards.json)."""
    return _load("landscape_cards.json")


def plan(plan_id: str) -> Plan:
    """An account whose plan no longer exists falls back to the free one."""
    return plans().get(plan_id) or plans()["free"]


# --------------------------------------------------------------------------- localised display texts
# The English files above are the source of truth; knowledge/<lang>.json only overrides display
# texts by stable id. Anything missing falls back to English.


@lru_cache
def _overlay(lang: str) -> dict:
    if lang == "en":
        return {}
    try:
        return _load(f"{lang}.json")
    except FileNotFoundError:
        return {}


def pigment_name(pid: str, lang: str = "en") -> str:
    return _overlay(lang).get("pigments", {}).get(pid) or pigments()[pid].name


def brush_text(bid: str, field: str, lang: str = "en") -> str:
    """field: name, purpose or beginner_tip."""
    return _overlay(lang).get("brushes", {}).get(bid, {}).get(field) or getattr(brushes()[bid], field)


def technique(tid: str, lang: str = "en") -> dict:
    """{name, description, levels{beginner, intermediate}, common_mistakes[]} in the given language."""
    base = methods()["techniques"][tid]
    over = _overlay(lang).get("techniques", {}).get(tid, {})
    return {**base, **over, "levels": {**base["levels"], **over.get("levels", {})}}


def tool_name(tool_id: str, lang: str = "en") -> str:
    base = landscape()
    return {**base["tools"], **base["craft_tools"]}[tool_id][lang]


def drying(lang: str = "en") -> dict[str, str]:
    return {**methods()["drying"], **_overlay(lang).get("drying", {})}


def family_label(family: str, lang: str = "en") -> str:
    return _overlay(lang).get("families", {}).get(family, {}).get("label") or recipes()[family]["label"]


def option_note(family: str, index: int, lang: str = "en") -> str:
    english = recipes()[family]["options"][index]["note"]
    if not english:
        return ""
    notes = _overlay(lang).get("families", {}).get(family, {}).get("notes", [])
    return (notes[index] if index < len(notes) else "") or english
