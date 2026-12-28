"""How many tutorials the administrators can start per day in a public deployment (APP_MODE=public).

Only administrators generate tutorials, so a single limit is left: GLOBAL_DAILY_COURSE_LIMIT, which caps the
GPU and AI bill whatever happens. Failed ones are given back. In local mode there is no limit and nothing is
recorded. One file: data/usage/<day>.json, the list of course ids started that day.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from backend.config import get_settings
from backend.schemas.account import Account
from backend.schemas.course import Course, CourseStatus
from backend.services import storage

_lock = threading.Lock()


class QuotaExceededError(Exception):
    pass


class Quota(BaseModel):
    """All None: unlimited (local mode)."""

    limit: int | None = None
    remaining: int | None = None


def _today() -> str:
    return datetime.now(ZoneInfo(get_settings().quota_timezone)).date().isoformat()


def _file():
    return get_settings().data_dir / "usage" / f"{_today()}.json"


def _load() -> list[str]:
    path = _file()
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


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
    with _lock:
        return Quota(limit=get_settings().global_daily_course_limit, remaining=_remaining(_load()))


def save_new_course(course: Course, account: Account | None) -> None:
    """Saves a course about to be generated, or raises QuotaExceededError. Checking and counting
    happen under one lock, so simultaneous requests cannot exceed the limit."""
    if account is None:
        storage.save_course(course)
        return
    with _lock:
        started = _load()
        if _remaining(started) == 0:
            raise QuotaExceededError
        storage.save_course(course)
        path = _file()
        storage.write_atomic(path, json.dumps([*started, course.id]))
        for old in path.parent.glob("*.json"):
            if old.name < path.name:
                old.unlink()  # only today's count is needed
