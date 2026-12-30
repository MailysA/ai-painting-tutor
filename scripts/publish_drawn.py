"""Publishes the drawn tutorials made by scripts/mini_courses.py in the real gallery.

    python -m scripts.publish_drawn            # shows what would be published
    python -m scripts.publish_drawn --write    # sends the pictures, then the tutorials
    python -m scripts.publish_drawn animals --write    # one collection only

Only the drawn tutorials of data/apercu/ are sent: nothing else of that folder, such as trial reviews. They belong to
the account of the tutorials already published. Running it again updates them. The site online must already know how
to read drawn tutorials: put it online first.
"""

import sys
from pathlib import Path

from backend.config import PROJECT_ROOT, get_settings
from backend.schemas.artwork import ArtworkRecord
from backend.schemas.course import Course
from backend.services import pictures, storage
from backend.services.store import store

SOURCE = PROJECT_ROOT / "data" / "apercu"


def drawn(source: Path, only: str | None = None) -> list[tuple[Course, ArtworkRecord]]:
    """The published drawn tutorials of a folder, or of one collection, oldest first."""
    courses = [Course.model_validate_json(f.read_bytes()) for f in source.glob("courses/*/course.json")]
    courses = sorted((c for c in courses if c.drawn and c.published and only in (None, c.collection)), key=lambda c: c.created_at)
    return [(c, ArtworkRecord.model_validate_json((source / "artworks" / c.artwork_id / "record.json").read_bytes())) for c in courses]


def gallery_owner() -> str:
    """The one account that already publishes."""
    owners = {data.get("owner") for _, data in store().all("courses", published=True)} - {None}
    if len(owners) != 1:
        raise SystemExit(f"{len(owners)} accounts publish in the gallery, one was expected: nothing was sent.")
    return owners.pop()


def send_pictures(source: Path, folder: str, write: bool) -> int:
    """How many pictures of a folder the bucket lacks, sent if write."""
    there = pictures.bucket().sizes(folder)
    files = [f for f in sorted((source / folder).rglob("*")) if f.is_file() and f.name not in pictures.RECORDS]
    todo = [f for f in files if there.get(f.relative_to(source).as_posix()) != f.stat().st_size]
    for f in todo if write else []:
        pictures.bucket().upload(f.relative_to(source).as_posix(), f)
    return len(todo)


def publish(source: Path, write: bool, only: str | None = None) -> int:
    owner, found = gallery_owner(), drawn(source, only)
    for course, artwork in found:
        count = send_pictures(source, f"artworks/{artwork.id}", write) + send_pictures(source, f"courses/{course.id}/stages", write)
        if write:  # last: a tutorial never shows without its pictures
            storage.update_artwork(artwork.model_copy(update={"owner": owner}))
            storage.save_course(course.model_copy(update={"owner": owner}))
        print(f"{course.published.title}: {len(course.steps)} steps, {count} pictures {'sent' if write else 'to send'}", flush=True)
    return len(found)


if __name__ == "__main__":
    if not get_settings().database_url or pictures.bucket() is None:
        sys.exit("DATABASE_URL, SUPABASE_URL and SUPABASE_SECRET_KEY must be set in .env.")
    write = "--write" in sys.argv
    only = next((x for x in sys.argv[1:] if x != "--write"), None)
    print(f"{publish(SOURCE, write, only)} tutorials {'published' if write else 'to publish'}")
