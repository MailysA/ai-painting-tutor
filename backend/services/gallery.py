"""Published tutorials: who can open them, and what each learner sees of them.

A tutorial belongs to the administrator who made it. Once published, any account can open it (free ones) or
the accounts whose plan includes the whole gallery. Learners never see the owner, and the colour mixes are
recomputed for the tubes they own: no AI and no GPU is involved, whatever the number of learners.
A tutorial is written once, in one language; its translations are stored with it (scripts/translations.py).
"""

from __future__ import annotations

import base64
import io
import re
import time
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

from PIL import Image
from pydantic import BaseModel

from backend.config import get_settings
from backend.schemas.account import Account
from backend.schemas.course import Course, CourseStatus
from backend.services import color_engine, doses, knowledge, progress_manager, storage
from backend.services.texts import tr

# Ids, file names and settings of the analysis and the steps; everything else is text written for the painter.
NOT_TEXT = {"hex", "source", "language", "certainty", "difficulty", "level", "image", "stage_image", "stage_source",
            "stage_mask", "stage_prompt", "brush_id", "brush_name", "tools", "wait", "color_keys", "colours", "numbered_instructions"}


class CatalogueEntry(BaseModel):
    id: str
    painting: str = ""  # see painting_key
    title: str
    artist: str
    date: str
    kind: str
    collection: str = "masters"
    url: str = ""  # page of the painting at the museum
    language: str
    steps: int
    free: bool
    locked: bool
    started: bool = False  # by the reader


class PreviewStep(BaseModel):
    number: int
    title: str
    picture: str  # small, as a data address: the whole preview comes in one answer


class Preview(BaseModel):
    steps: list[PreviewStep]
    colours: int
    brushes: list[str]
    width_cm: float
    height_cm: float


def painting_key(course: Course) -> str:
    """The same before and after publication: the number of the museum, or the id of a drawn tutorial."""
    museum = re.search(r"metmuseum\.org/.*/(\d+)$", course.published.url if course.published else "")
    return f"met-{museum[1]}" if museum else course.id


@lru_cache(maxsize=600)
def _small(path: str, stamp: float) -> str:
    """stamp: date of the picture, so that a new version is read again."""
    with Image.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((420, 420))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=76)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def preview(course: Course, lang: str | None) -> Preview:
    """What a visitor sees before choosing: the pictures and titles of the steps, not their instructions."""
    course = in_language(course, lang)

    def picture(name: str) -> str:
        path = Path(storage.course_file(course.id, name))
        return _small(str(path), path.stat().st_mtime)

    return Preview(steps=[PreviewStep(number=s.number, title=s.title, picture=picture(s.stage_image)) for s in course.steps if s.stage_image],
                   colours=len({k for s in course.steps for k in s.color_keys}), brushes=list(dict.fromkeys(s.brush_name for s in course.steps)),
                   width_cm=course.materials.canvas_width_cm, height_cm=course.materials.canvas_height_cm)


def is_locked(course: Course, account: Account | None) -> bool:
    if course.published is None or course.published.free:
        return False
    return account is None or not knowledge.plan(account.plan).full_gallery


_kept: dict[str, tuple[float, list[Course]]] = {}
KEEP_S = 60


def published() -> list[Course]:
    """Online, where nobody can publish, the list is read from the database once a minute and not at every click: a
    crowd would use up the traffic allowed by Supabase. Callers never change these tutorials, they make copies."""
    s = get_settings()
    if not (s.database_url and s.app_mode == "public" and not s.admin_emails.strip()):
        return _published()
    when, found = _kept.get(s.database_url, (0.0, []))
    if not when or time.monotonic() - when > KEEP_S:
        found = _published()
        _kept[s.database_url] = (time.monotonic(), found)
    return found


def _published() -> list[Course]:
    found = [c for c in storage.list_courses(published=True) if c.published and c.status == CourseStatus.done]
    return sorted(found, key=lambda c: c.published.at, reverse=True)


def catalogue(account: Account | None, lang: str | None = None) -> list[CatalogueEntry]:
    entries = []
    started = progress_manager.started_by(account) if account or get_settings().app_mode == "local" else set()
    for c in published():
        c = in_language(c, lang)
        p = c.published
        entries.append(CatalogueEntry(
            id=c.id, painting=painting_key(c), title=p.title, artist=p.artist, date=p.date, kind=p.kind, collection=c.collection, url=p.url,
            language=c.materials.language, steps=len(c.steps),
            free=p.free, locked=is_locked(c, account), started=c.id in started))
    return entries


def _map_texts(value, change: Callable[[str], str]):
    if isinstance(value, dict):
        return {k: v if k in NOT_TEXT else _map_texts(v, change) for k, v in value.items()}
    if isinstance(value, list):
        return [_map_texts(v, change) for v in value]
    return change(value) if isinstance(value, str) else value


def texts(course: Course) -> list[str]:
    """Every text to translate, once each, in reading order."""
    found: dict[str, None] = {}

    def note(text: str) -> str:
        if text.strip():
            found[text] = None
        return text

    note(course.title)
    data = course.model_dump(mode="json", include={"analysis", "steps"})
    _map_texts([data["steps"], data["analysis"]], note)
    return list(found)


def drawn_note(artist: str, lang: str) -> str:
    """How a drawn model was made. artist: the painter it is drawn from, if any."""
    return tr("drawn_after_note", lang, artist=artist) if artist else tr("drawn_note", lang)


def in_language(course: Course, lang: str | None) -> Course:
    """The tutorial in the reader's language if it was translated, else as it was written.
    Always a copy without the stored translations: they are not for the pages. The steps get the amounts of their
    colours here, once the mixes are final."""
    words = course.translations.get(lang or "")
    shown = course.model_copy(update={"translations": {}})
    if not words or course.materials.language == lang:
        return doses.with_colours(shown, lang)

    def change(text: str) -> str:
        return words.get(text, text)

    data = course.model_dump(mode="json", include={"analysis", "steps"})
    for step in data["steps"]:
        step["brush_name"] = knowledge.brush_text(step["brush_id"], "name", lang)
    if data["analysis"]:
        data["analysis"]["language"] = lang
    shown = Course.model_validate(shown.model_dump() | _map_texts(data, change))
    shown.materials.language = lang
    if shown.published:
        shown.published.title = change(shown.published.title)
    shown.palette_mixes = {key: color_engine.mix(m.target_hex, course.materials.pigment_ids, change(m.target_name), lang)
                           for key, m in course.palette_mixes.items()}
    shown.reconstruction_disclaimer = drawn_note(course.published.artist if course.published else "", lang) if course.drawn else tr("disclaimer", lang)
    return doses.with_colours(shown, lang)


def for_learner(course: Course, account: Account) -> Course:
    """The same tutorial without its owner, with the mixes made from the learner's own tubes."""
    shown = course.model_copy(update={"owner": None})
    if account.pigment_ids:
        lang = course.materials.language
        shown.materials = course.materials.model_copy(update={"pigment_ids": account.pigment_ids})
        shown.palette_mixes = {key: color_engine.mix(m.target_hex, account.pigment_ids, m.target_name, lang)
                               for key, m in course.palette_mixes.items()}
    return shown
