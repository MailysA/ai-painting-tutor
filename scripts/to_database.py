"""Copies the records of DATA_DIR into the database of DATABASE_URL. The files are only read, never changed.

    APP_MODE=public DATA_DIR=data/public python -m scripts.to_database            # shows what would be copied
    APP_MODE=public DATA_DIR=data/public python -m scripts.to_database --write    # copies what is missing

Records already in the database are kept: running it twice is harmless.
"""

import sys

from backend.config import get_settings
from backend.services.store import COLLECTIONS, FileStore, store


def copy(write: bool) -> dict[str, tuple[int, int]]:
    """{collection: (records to copy, records already there)}"""
    files, database = FileStore(), store()
    counts = {}
    for collection in COLLECTIONS:
        known = {id_ for id_, _ in database.all(collection)}
        missing = [(id_, data) for id_, data in files.all(collection) if id_ not in known]
        for id_, data in missing if write else []:
            owner = id_.split("/")[0] if collection == "progress" else data.get("owner") if isinstance(data, dict) else None
            database.put(collection, id_, data, owner)
        counts[collection] = (len(missing), len(known))
    return counts


if __name__ == "__main__":
    if not get_settings().database_url:
        sys.exit("DATABASE_URL is not set in .env.")
    write = "--write" in sys.argv
    for name, (missing, there) in copy(write).items():
        print(f"{name}: {missing} {'copied' if write else 'to copy'}, {there} already there")
