"""Local file persistence (MVP). Layout:

data/artworks/<artwork_id>/original.png, record.json
data/courses/<course_id>/course.json, progress.json, stages/stage_XX.png
"""

from __future__ import annotations

import threading
import uuid
from pathlib import Path

from PIL import Image

from backend.config import get_settings
from backend.schemas.artwork import ArtworkRecord
from backend.schemas.course import Course

_lock = threading.Lock()


class NotFoundError(KeyError):
    pass


class ImageTooLargeError(ValueError):
    pass


def _root() -> Path:
    return get_settings().data_dir


def _safe_id(id_: str) -> str:
    # ids are uuid hex; reject anything that could escape the data dir
    if not id_.isalnum():
        raise NotFoundError(id_)
    return id_


def artwork_dir(artwork_id: str) -> Path:
    return _root() / "artworks" / _safe_id(artwork_id)


def course_dir(course_id: str) -> Path:
    return _root() / "courses" / _safe_id(course_id)


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


# --------------------------------------------------------------------------- artworks


def save_artwork(filename: str, data: bytes, owner: str | None = None) -> ArtworkRecord:
    import io

    img = Image.open(io.BytesIO(data))
    if img.width * img.height > 40_000_000:
        raise ImageTooLargeError("Image dimensions exceed the 40 megapixel limit.")
    img.verify()  # raises on corrupt / non-image files
    img = Image.open(io.BytesIO(data)).convert("RGB")
    artwork_id = uuid.uuid4().hex
    d = artwork_dir(artwork_id)
    d.mkdir(parents=True, exist_ok=True)
    img.save(d / "original.png")
    rec = ArtworkRecord(id=artwork_id, owner=owner, filename=filename, width=img.width, height=img.height)
    write_atomic(d / "record.json", rec.model_dump_json(indent=2))
    return rec


def get_artwork(artwork_id: str) -> ArtworkRecord:
    p = artwork_dir(artwork_id) / "record.json"
    if not p.exists():
        raise NotFoundError(artwork_id)
    return ArtworkRecord.model_validate_json(p.read_text(encoding="utf-8"))


def update_artwork(rec: ArtworkRecord) -> None:
    write_atomic(artwork_dir(rec.id) / "record.json", rec.model_dump_json(indent=2))


def artwork_image_path(artwork_id: str) -> Path:
    p = artwork_dir(artwork_id) / "original.png"
    if not p.exists():
        raise NotFoundError(artwork_id)
    return p


def list_artworks(owner: str | None) -> list[ArtworkRecord]:
    """Artworks of one account (None: those made in local mode)."""
    records = [get_artwork(p.parent.name) for p in (_root() / "artworks").glob("*/record.json")]
    return [r for r in records if r.owner == owner]


# --------------------------------------------------------------------------- courses


def new_course_id() -> str:
    return uuid.uuid4().hex


def save_course(course: Course) -> None:
    with _lock:
        write_atomic(course_dir(course.id) / "course.json", course.model_dump_json(indent=2))


def get_course(course_id: str) -> Course:
    p = course_dir(course_id) / "course.json"
    if not p.exists():
        raise NotFoundError(course_id)
    return Course.model_validate_json(p.read_text(encoding="utf-8"))


def list_courses(owner: str | None = None) -> list[Course]:
    """All courses, or only those of one account."""
    root = _root() / "courses"
    if not root.exists():
        return []
    courses = []
    for p in root.glob("*/course.json"):
        try:
            courses.append(Course.model_validate_json(p.read_text(encoding="utf-8")))
        except ValueError:
            continue
    if owner is not None:
        courses = [c for c in courses if c.owner == owner]
    return sorted(courses, key=lambda c: c.created_at, reverse=True)


def course_file(course_id: str, relative: str) -> Path:
    base = course_dir(course_id).resolve()
    p = (base / relative).resolve()
    if base not in p.parents or not p.exists():
        raise NotFoundError(relative)
    return p
