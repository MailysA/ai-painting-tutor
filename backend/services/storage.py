"""Artworks and tutorials. Records go through store.py (files or database); pictures are files, with an
optional copy in Supabase Storage (pictures.py):

data/artworks/<artwork_id>/original.png
data/courses/<course_id>/stages/stage_XX.png
"""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from PIL import Image

from backend.config import get_settings
from backend.schemas.artwork import ArtworkRecord
from backend.schemas.course import Course
from backend.services import pictures
from backend.services.store import store, write_atomic  # noqa: F401  (write_atomic is used by other modules)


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


def open_course_dir(course_id: str) -> Path:
    """The folder of a finished course, with its pictures."""
    d = course_dir(course_id)
    pictures.restore(f"courses/{course_id}/stages")
    return d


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
    pictures.try_save(f"artworks/{artwork_id}")
    rec = ArtworkRecord(id=artwork_id, owner=owner, filename=filename, width=img.width, height=img.height)
    update_artwork(rec)
    return rec


def get_artwork(artwork_id: str) -> ArtworkRecord:
    data = store().get("artworks", _safe_id(artwork_id))
    if data is None:
        raise NotFoundError(artwork_id)
    return ArtworkRecord.model_validate(data)


def update_artwork(rec: ArtworkRecord) -> None:
    store().put("artworks", rec.id, rec.model_dump(mode="json"), rec.owner)


def artwork_image_path(artwork_id: str) -> Path:
    p = artwork_dir(artwork_id) / "original.png"
    pictures.restore(f"artworks/{artwork_id}")
    if not p.exists():
        raise NotFoundError(artwork_id)
    return p


def list_artworks(owner: str | None) -> list[ArtworkRecord]:
    """Artworks of one account (None: those made in local mode)."""
    records = [ArtworkRecord.model_validate(data) for _, data in store().all("artworks", owner)]
    return [r for r in records if r.owner == owner]


def delete_artwork(artwork_id: str) -> None:
    pictures.delete(f"artworks/{_safe_id(artwork_id)}")  # first: if it fails, the record is still there to try again
    store().delete("artworks", artwork_id)
    shutil.rmtree(artwork_dir(artwork_id), ignore_errors=True)


# --------------------------------------------------------------------------- courses


def new_course_id() -> str:
    return uuid.uuid4().hex


def save_course(course: Course) -> None:
    store().put("courses", _safe_id(course.id), course.model_dump(mode="json"), course.owner)


def get_course(course_id: str) -> Course:
    data = store().get("courses", _safe_id(course_id))
    if data is None:
        raise NotFoundError(course_id)
    return Course.model_validate(data)


def delete_course(course_id: str) -> None:
    pictures.delete(f"courses/{_safe_id(course_id)}")
    store().delete("owner_progress", course_id)
    store().delete("courses", course_id)
    shutil.rmtree(course_dir(course_id), ignore_errors=True)


def list_courses(owner: str | None = None, published: bool = False) -> list[Course]:
    """All courses, or only those of one account, or those of the gallery."""
    courses = []
    for _, data in store().all("courses", owner, published):
        try:
            courses.append(Course.model_validate(data))
        except ValueError:
            continue
    return sorted(courses, key=lambda c: c.created_at, reverse=True)


def course_file(course_id: str, relative: str) -> Path:
    base = open_course_dir(course_id).resolve()
    p = (base / relative).resolve()
    if base not in p.parents:
        raise NotFoundError(relative)
    if not p.exists() and p.suffix == ".png":
        pictures.restore_file(p.relative_to(_root().resolve()).as_posix())
    if not p.exists():
        raise NotFoundError(relative)
    return p
