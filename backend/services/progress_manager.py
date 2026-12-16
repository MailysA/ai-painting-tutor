"""Local progress tracking for a course (current step + completed steps)."""

from datetime import datetime, timezone

from backend.schemas.course import Progress
from backend.services import storage


def get_progress(course_id: str) -> Progress:
    storage.get_course(course_id)  # raises NotFoundError if missing
    p = storage.course_dir(course_id) / "progress.json"
    if not p.exists():
        return Progress(course_id=course_id)
    return Progress.model_validate_json(p.read_text(encoding="utf-8"))


def update_progress(course_id: str, current_step: int, completed_steps: list[int]) -> Progress:
    course = storage.get_course(course_id)
    n = len(course.steps)
    if n and not 1 <= current_step <= n:
        raise ValueError(f"current_step must be between 1 and {n}")
    completed = sorted({s for s in completed_steps if 1 <= s <= max(n, 1)})
    progress = Progress(course_id=course_id, current_step=current_step, completed_steps=completed,
                        updated_at=datetime.now(timezone.utc))
    storage.write_atomic(storage.course_dir(course_id) / "progress.json", progress.model_dump_json(indent=2))
    return progress
