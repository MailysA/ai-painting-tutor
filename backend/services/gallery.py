"""Published tutorials: who can open them, and what each learner sees of them.

A tutorial belongs to the administrator who made it. Once published, any account can open it (free ones) or
the accounts whose plan includes the whole gallery. Learners never see the owner, and the colour mixes are
recomputed for the tubes they own: no AI and no GPU is involved, whatever the number of learners.
A tutorial is written once, in one language; its translations are stored with it (scripts/translations.py).
"""

from __future__ import annotations

from collections.abc import Callable

from pydantic import BaseModel

from backend.schemas.account import Account
from backend.schemas.course import Course, CourseStatus
from backend.services import color_engine, knowledge, storage
from backend.services.texts import tr

# Ids, file names and settings of the analysis and the steps; everything else is text written for the painter.
NOT_TEXT = {"hex", "source", "language", "certainty", "difficulty", "level", "image", "stage_image", "stage_source",
            "stage_mask", "stage_prompt", "brush_id", "brush_name", "tools", "wait", "color_keys"}


class CatalogueEntry(BaseModel):
    id: str
    title: str
    artist: str
    date: str
    kind: str
    url: str = ""  # page of the painting at the museum
    level: str
    language: str
    difficulty: int | None
    steps: int
    free: bool
    locked: bool


def is_locked(course: Course, account: Account | None) -> bool:
    if course.published is None or course.published.free:
        return False
    return account is None or not knowledge.plan(account.plan).full_gallery


def published() -> list[Course]:
    found = [c for c in storage.list_courses(published=True) if c.published and c.status == CourseStatus.done]
    return sorted(found, key=lambda c: c.published.at, reverse=True)


def catalogue(account: Account | None, lang: str | None = None) -> list[CatalogueEntry]:
    entries = []
    for c in published():
        c = in_language(c, lang)
        score = c.analysis.difficulty_score if c.analysis else None
        p = c.published
        entries.append(CatalogueEntry(
            id=c.id, title=p.title, artist=p.artist, date=p.date, kind=p.kind, url=p.url, level=c.materials.level,
            language=c.materials.language, difficulty=score.score if score else None, steps=len(c.steps),
            free=p.free, locked=is_locked(c, account)))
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


def in_language(course: Course, lang: str | None) -> Course:
    """The tutorial in the reader's language if it was translated, else as it was written.
    Always a copy without the stored translations: they are not for the pages."""
    words = course.translations.get(lang or "")
    shown = course.model_copy(update={"translations": {}})
    if not words or course.materials.language == lang:
        return shown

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
    shown.reconstruction_disclaimer = tr("disclaimer", lang)
    return shown


def for_learner(course: Course, account: Account) -> Course:
    """The same tutorial without its owner, with the mixes made from the learner's own tubes."""
    shown = course.model_copy(update={"owner": None})
    if account.pigment_ids:
        lang = course.materials.language
        shown.materials = course.materials.model_copy(update={"pigment_ids": account.pigment_ids})
        shown.palette_mixes = {key: color_engine.mix(m.target_hex, account.pigment_ids, m.target_name, lang)
                               for key, m in course.palette_mixes.items()}
    return shown
