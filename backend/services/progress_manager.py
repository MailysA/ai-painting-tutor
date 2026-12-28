"""Progress in a tutorial (current step + completed steps).

The owner's progress is kept with the tutorial; each learner's own is in data/progress/<account>/<course>.json.
"""

import shutil
from datetime import datetime, timezone
from pathlib import Path

from backend.config import get_settings
from backend.schemas.account import Account
from backend.schemas.course import Course, Progress
from backend.services import storage


def _learner_dir(account_id: str) -> Path:
    if not account_id.isalnum():
        raise storage.NotFoundError(account_id)
    return get_settings().data_dir / "progress" / account_id


def _path(course_id: str, account: Account | None) -> Path:
    course: Course = storage.get_course(course_id)  # raises NotFoundError if missing
    if account is None or course.owner == account.id:
        return storage.course_dir(course_id) / "progress.json"
    return _learner_dir(account.id) / f"{course.id}.json"


def get_progress(course_id: str, account: Account | None = None) -> Progress:
    p = _path(course_id, account)
    if not p.exists():
        return Progress(course_id=course_id)
    return Progress.model_validate_json(p.read_text(encoding="utf-8"))


def update_progress(course_id: str, current_step: int, completed_steps: list[int],
                    account: Account | None = None) -> Progress:
    n = len(storage.get_course(course_id).steps)
    if n and not 1 <= current_step <= n:
        raise ValueError(f"current_step must be between 1 and {n}")
    completed = sorted({s for s in completed_steps if 1 <= s <= max(n, 1)})
    progress = Progress(course_id=course_id, current_step=current_step, completed_steps=completed,
                        updated_at=datetime.now(timezone.utc))
    storage.write_atomic(_path(course_id, account), progress.model_dump_json(indent=2))
    return progress


def started(account_id: str) -> list[str]:
    """Ids of the gallery tutorials this learner has opened, the latest first."""
    files = _learner_dir(account_id).glob("*.json")
    return [p.stem for p in sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)]


def forget(account_id: str) -> None:
    shutil.rmtree(_learner_dir(account_id), ignore_errors=True)
