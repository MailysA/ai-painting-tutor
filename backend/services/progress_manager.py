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


def get_progress(course_id: str, account: Account | None = None) -> Progress:
    data = store().get(*_place(course_id, account))
    return Progress.model_validate(data) if data else Progress(course_id=course_id)


def update_progress(course_id: str, current_step: int, completed_steps: list[int],
                    account: Account | None = None) -> Progress:
    n = len(storage.get_course(course_id).steps)
    if n and not 1 <= current_step <= n:
        raise ValueError(f"current_step must be between 1 and {n}")
    completed = sorted({s for s in completed_steps if 1 <= s <= max(n, 1)})
    progress = Progress(course_id=course_id, current_step=current_step, completed_steps=completed,
                        updated_at=datetime.now(timezone.utc))
    store().put(*_place(course_id, account), progress.model_dump(mode="json"), account.id if account else None)
    return progress


def started(account_id: str) -> list[str]:
    """Ids of the gallery tutorials this learner has opened, the latest first."""
    mine = sorted(store().all("progress", account_id), key=lambda p: p[1]["updated_at"], reverse=True)
    return [data["course_id"] for _, data in mine]


def forget(account_id: str) -> None:
    for id_, _ in store().all("progress", account_id):
        store().delete("progress", id_)
