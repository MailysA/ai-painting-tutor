"""How many tutorials the administrators can start per day in a public deployment (APP_MODE=public).

Only administrators generate tutorials, so a single limit is left: GLOBAL_DAILY_COURSE_LIMIT, which caps the
GPU and AI bill whatever happens. Failed ones are given back. In local mode there is no limit and nothing is
recorded. One record per day: the ids of the tutorials started.
"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from backend.config import get_settings
from backend.schemas.account import Account
from backend.schemas.course import Course, CourseStatus
from backend.services import storage
from backend.services.store import store


class QuotaExceededError(Exception):
    pass


class Quota(BaseModel):
    """All None: unlimited (local mode)."""

    limit: int | None = None
    remaining: int | None = None


def _today() -> str:
    return datetime.now(ZoneInfo(get_settings().quota_timezone)).date().isoformat()


def _load() -> list[str]:
    return (store().get("usage", _today()) or {"courses": []})["courses"]


def _counts(course_id: str) -> bool:
    try:
        return storage.get_course(course_id).status != CourseStatus.failed
    except storage.NotFoundError:
        return True  # deleted since: it was generated all the same


def _remaining(started: list[str]) -> int:
    return max(0, get_settings().global_daily_course_limit - sum(map(_counts, started)))


def status(account: Account | None) -> Quota:
    if account is None:
        return Quota()
    with store().lock():
        return Quota(limit=get_settings().global_daily_course_limit, remaining=_remaining(_load()))


def save_new_course(course: Course, account: Account | None) -> None:
    """Saves a course about to be generated, or raises QuotaExceededError. Checking and counting
    happen under one lock, so simultaneous requests cannot exceed the limit."""
    if account is None:
        storage.save_course(course)
        return
    with store().lock():
        started = _load()
        if _remaining(started) == 0:
            raise QuotaExceededError
        storage.save_course(course)
        today = _today()
        store().put("usage", today, {"courses": [*started, course.id]})
        for day, _ in store().all("usage"):
            if day < today:
                store().delete("usage", day)  # only today's count is needed
