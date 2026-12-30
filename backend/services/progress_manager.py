"""Progress in a tutorial (current step + completed steps).

The owner's progress goes with the tutorial; each learner has their own, under <account>/<course>.
"""

from datetime import datetime, timezone

from backend.schemas.account import Account
from backend.schemas.course import Progress
from backend.services import storage
from backend.services.store import store


def _place(course_id: str, account: Account | None) -> tuple[str, str]:
    course = storage.get_course(course_id)  # raises NotFoundError if missing
    if account is None or course.owner == account.id:
        return "owner_progress", course.id
    return "progress", f"{account.id}/{course.id}"


def _read(data: dict) -> Progress:
    """Before 2026-12-30 opening a tutorial was enough to record it: those count as started only if the painter moved on."""
    moved = data["current_step"] > 1 or bool(data.get("completed_steps"))
    return Progress.model_validate({"started": moved} | data)


def get_progress(course_id: str, account: Account | None = None) -> Progress:
    data = store().get(*_place(course_id, account))
    return _read(data) if data else Progress(course_id=course_id)


def update_progress(course_id: str, current_step: int, completed_steps: list[int],
                    account: Account | None = None) -> Progress:
    n = len(storage.get_course(course_id).steps)
    if n and not 1 <= current_step <= n:
        raise ValueError(f"current_step must be between 1 and {n}")
    completed = sorted({s for s in completed_steps if 1 <= s <= max(n, 1)})
    progress = Progress(course_id=course_id, current_step=current_step, completed_steps=completed, started=True,
                        updated_at=datetime.now(timezone.utc))
    store().put(*_place(course_id, account), progress.model_dump(mode="json"), account.id if account else None)
    return progress


def started(account_id: str) -> list[str]:
    """Ids of the gallery tutorials this learner is painting, the latest first."""
    mine = sorted(store().all("progress", account_id), key=lambda p: p[1]["updated_at"], reverse=True)
    return [data["course_id"] for _, data in mine if _read(data).started]


def started_by(account: Account | None) -> set[str]:
    """The same, with the tutorials the account made itself (None: everything painted in local mode)."""
    own = {id_ for id_, data in store().all("owner_progress") if _read(data).started}
    if account is None:
        return own
    if own:
        own &= {id_ for id_, _ in store().all("courses", account.id)}
    return own | set(started(account.id))


def stop(course_id: str, account: Account | None = None) -> None:
    """The painter no longer wants it among their paintings: as if it had never been started."""
    store().delete(*_place(course_id, account))


def forget(account_id: str) -> None:
    for id_, _ in store().all("progress", account_id):
        store().delete("progress", id_)
