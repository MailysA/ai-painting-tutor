"""Copies the database and the online pictures to this computer. Nothing online is changed.

    python -m scripts.backup

data/backup/<date>/     every record: accounts, tutorials, progress (the last 8 backups are kept)
data/backup/pictures/   the pictures; only the new ones are downloaded

To put things back: DATA_DIR=data/backup/<date> python -m scripts.to_database --write
                    DATA_DIR=data/backup/pictures python -m scripts.to_storage --write
The files hold the testers' names and addresses: keep them on this computer.
"""

import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from backend.config import PROJECT_ROOT, get_settings
from backend.services import pictures
from backend.services.store import COLLECTIONS, FileStore, store, write_atomic

KEEP = 8
DATED = re.compile(r"\d{4}-\d\d-\d\d_\d{4}")


def save_records(folder: Path) -> dict[str, int]:
    """In the same layout as DATA_DIR. The folder gets its final name only once complete."""
    tmp, counts = folder.with_name(folder.name + ".tmp"), {}
    shutil.rmtree(tmp, ignore_errors=True)
    for collection in COLLECTIONS:
        records = store().all(collection)
        for id_, data in records:
            write_atomic(tmp / FileStore.PATTERNS[collection].format(id_), json.dumps(data, ensure_ascii=False, indent=2))
        counts[collection] = len(records)
    if not any(counts.values()):
        raise RuntimeError("The database is empty: nothing was saved, and the earlier backups are kept.")
    shutil.rmtree(folder, ignore_errors=True)
    tmp.rename(folder)
    return counts


def save_pictures(folder: Path) -> int:
    online = {name: size for top in ("artworks", "courses", "photos") for name, size in pictures.bucket().sizes(top).items()}
    todo = [n for n, size in online.items() if not (folder / n).exists() or (folder / n).stat().st_size != size]

    def fetch(name: str) -> None:
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_name(target.name + ".part")
        part.write_bytes(pictures.bucket().download(name))
        part.replace(target)

    with ThreadPoolExecutor(pictures.WORKERS) as pool:
        list(pool.map(fetch, todo))
    return len(todo)


def backup(root: Path, now: datetime) -> tuple[dict[str, int], int]:
    counts = save_records(root / now.strftime("%Y-%m-%d_%H%M"))
    for old in sorted(d for d in root.iterdir() if d.is_dir() and DATED.fullmatch(d.name))[:-KEEP]:
        shutil.rmtree(old)
    return counts, save_pictures(root / "pictures") if pictures.bucket() else 0


if __name__ == "__main__":
    if not get_settings().database_url:
        sys.exit("DATABASE_URL is not set in .env.")
    root = PROJECT_ROOT / "data" / "backup"
    counts, new = backup(root, datetime.now())
    print(f"Saved in {root}: " + ", ".join(f"{n} {c}" for c, n in counts.items()) + f"; {new} new pictures")
