"""Published tutorials: who can open them, and what each learner sees of them.

A tutorial belongs to the administrator who made it. Once published, any account can open it (free ones) or
the accounts whose plan includes the whole gallery. Learners never see the owner, and the colour mixes are
recomputed for the tubes they own: no AI and no GPU is involved, whatever the number of learners.
"""

from __future__ import annotations

from pydantic import BaseModel

from backend.schemas.account import Account
from backend.schemas.course import Course, CourseStatus
from backend.services import color_engine, knowledge, storage


class CatalogueEntry(BaseModel):
    id: str
    title: str
    artist: str
    date: str
    kind: str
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


def catalogue(account: Account | None) -> list[CatalogueEntry]:
    entries = []
    for c in published():
        score = c.analysis.difficulty_score if c.analysis else None
        p = c.published
        entries.append(CatalogueEntry(
            id=c.id, title=p.title, artist=p.artist, date=p.date, kind=p.kind, level=c.materials.level,
            language=c.materials.language, difficulty=score.score if score else None, steps=len(c.steps),
            free=p.free, locked=is_locked(c, account)))
    return entries


def for_learner(course: Course, account: Account) -> Course:
    """The same tutorial without its owner, with the mixes made from the learner's own tubes."""
    shown = course.model_copy(update={"owner": None})
    if account.pigment_ids:
        lang = course.materials.language
        shown.materials = course.materials.model_copy(update={"pigment_ids": account.pigment_ids})
        shown.palette_mixes = {key: color_engine.mix(m.target_hex, account.pigment_ids, m.target_name, lang)
                               for key, m in course.palette_mixes.items()}
    return shown
