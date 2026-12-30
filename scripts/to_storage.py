"""Copies the pictures of DATA_DIR to the private Supabase Storage bucket. The files are only read, never changed.

    APP_MODE=public DATA_DIR=data/public python -m scripts.to_storage            # shows what would be sent
    APP_MODE=public DATA_DIR=data/public python -m scripts.to_storage --write    # sends what is missing

Pictures already in the bucket are skipped: running it twice is harmless.
"""

import sys

from backend.config import get_settings
from backend.services import pictures


def folders() -> list[str]:
    root = get_settings().data_dir
    found = [f.parent for f in root.glob("artworks/*/original.png")] + [d for d in root.glob("courses/*/stages") if d.is_dir()]
    found += [d for d in root.glob("photos/*") if d.is_dir()]
    return sorted(f.relative_to(root).as_posix() for f in found)


def copy(write: bool) -> tuple[int, int]:
    """(files, bytes) missing from the bucket, sent if write."""
    files = size = 0
    for folder in folders():
        todo = pictures.missing(folder)
        files, size = files + len(todo), size + sum(f.stat().st_size for _, f in todo)
        if write:
            pictures.save(folder)
    return files, size


if __name__ == "__main__":
    if pictures.bucket() is None:
        sys.exit("SUPABASE_URL and SUPABASE_SECRET_KEY must be set in .env.")
    write = "--write" in sys.argv
    if write:
        pictures.bucket().create()
    count, size = copy(write)
    print(f"{count} pictures {'sent' if write else 'to send'} ({size / 1e6:.0f} MB)")
