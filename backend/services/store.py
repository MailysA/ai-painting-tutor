"""Where the records are kept: accounts, tutorials, artworks, progress, daily count. Pictures are files, not records.

- By default, one JSON file per record under DATA_DIR.
- With DATABASE_URL (Supabase or any PostgreSQL), one row per record in app.documents. The table is in its own
  schema with row level security and no policy, so Supabase's public web API cannot read it: only this backend,
  which connects with the database password, can.

A record is a JSON object with an id and, for some collections, the account it belongs to.
"""

from __future__ import annotations

import atexit
import json
import threading
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Iterator, Literal, Protocol

from backend.config import get_settings

# "progress" ids are <account>/<course>; "owner_progress" is the progress of the person who made the tutorial.
Collection = Literal["accounts", "artworks", "courses", "progress", "owner_progress", "usage", "settings", "feedback", "reviews", "favourites"]
COLLECTIONS: tuple[Collection, ...] = ("accounts", "artworks", "courses", "progress", "owner_progress", "usage", "settings", "feedback", "reviews", "favourites")


class Store(Protocol):
    def get(self, collection: Collection, id_: str) -> dict | None: ...
    def put(self, collection: Collection, id_: str, data: dict, owner: str | None = None) -> None: ...
    def delete(self, collection: Collection, id_: str) -> None: ...
    def all(self, collection: Collection, owner: str | None = None, published: bool = False) -> list[tuple[str, dict]]: ...
    def lock(self) -> contextmanager: ...


def _checked(id_: str) -> str:
    """Ids become file names: nothing but letters, digits, dashes and one separator."""
    if not id_ or not all(part and part.replace("-", "").isalnum() for part in id_.split("/")) or id_.count("/") > 1:
        raise KeyError(id_)
    return id_


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def _read(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {"courses": data} if isinstance(data, list) else data  # daily counts were once a bare list


class FileStore:
    PATTERNS = {"accounts": "accounts/{}.json", "artworks": "artworks/{}/record.json", "courses": "courses/{}/course.json",
                "owner_progress": "courses/{}/progress.json", "progress": "progress/{}.json", "usage": "usage/{}.json",
                "settings": "settings/{}.json", "feedback": "feedback/{}.json", "reviews": "reviews/{}.json",
                "favourites": "favourites/{}.json"}
    _lock = threading.RLock()

    def _path(self, collection: Collection, id_: str) -> Path:
        return get_settings().data_dir / self.PATTERNS[collection].format(_checked(id_))

    def get(self, collection: Collection, id_: str) -> dict | None:
        path = self._path(collection, id_)
        return _read(path) if path.exists() else None

    def put(self, collection: Collection, id_: str, data: dict, owner: str | None = None) -> None:
        with self._lock:
            write_atomic(self._path(collection, id_), json.dumps(data, ensure_ascii=False, indent=2))

    def delete(self, collection: Collection, id_: str) -> None:
        self._path(collection, id_).unlink(missing_ok=True)

    def all(self, collection: Collection, owner: str | None = None, published: bool = False) -> list[tuple[str, dict]]:
        root = get_settings().data_dir
        before, after = self.PATTERNS[collection].split("{}")
        depth = "*/*" if collection == "progress" else "*"
        found = []
        for path in root.glob(before + depth + after):
            id_ = str(path.relative_to(root))[len(before):-len(after)]
            try:
                data = _read(path)
            except ValueError:
                continue
            belongs = id_.split("/")[0] == owner if collection == "progress" else data.get("owner") == owner
            if (owner is None or belongs) and (not published or data.get("published")):
                found.append((id_, data))
        return found

    @contextmanager
    def lock(self) -> Iterator[None]:
        with self._lock:
            yield


SCHEMA = """
create schema if not exists app;
create table if not exists app.documents (
    collection text not null,
    id text not null,
    owner text,
    data jsonb not null,
    updated_at timestamptz not null default now(),
    primary key (collection, id)
);
create index if not exists documents_owner on app.documents (collection, owner);
create index if not exists documents_published on app.documents (collection) where data ->> 'published' is not null;
alter table app.documents enable row level security;
revoke all on schema app from public;
revoke all on app.documents from public;
"""


class PostgresStore:
    def __init__(self, url: str):
        from psycopg.conninfo import conninfo_to_dict, make_conninfo
        from psycopg_pool import ConnectionPool

        parts = conninfo_to_dict(url)
        if parts.get("host") not in ("localhost", "127.0.0.1", None):
            parts.setdefault("sslmode", "require")
        # prepare_threshold: Supabase's connection pooler does not support prepared statements.
        self.pool = ConnectionPool(make_conninfo(**parts), min_size=1, max_size=5, open=True, timeout=15,
                                   kwargs={"prepare_threshold": None, "autocommit": True}, check=ConnectionPool.check_connection)
        atexit.register(self.pool.close)
        self._lock = threading.RLock()
        with self.pool.connection() as c:
            if c.execute("select to_regclass('app.documents')").fetchone()[0] is None:
                c.execute(SCHEMA)

    def get(self, collection: Collection, id_: str) -> dict | None:
        with self.pool.connection() as c:
            row = c.execute("select data from app.documents where collection = %s and id = %s", (collection, _checked(id_))).fetchone()
        return row[0] if row else None

    def put(self, collection: Collection, id_: str, data: dict, owner: str | None = None) -> None:
        from psycopg.types.json import Jsonb

        with self.pool.connection() as c:
            c.execute("insert into app.documents (collection, id, owner, data) values (%s, %s, %s, %s) on conflict (collection, id) "
                      "do update set owner = excluded.owner, data = excluded.data, updated_at = now()",
                      (collection, _checked(id_), owner, Jsonb(data)))

    def delete(self, collection: Collection, id_: str) -> None:
        with self.pool.connection() as c:
            c.execute("delete from app.documents where collection = %s and id = %s", (collection, _checked(id_)))

    def all(self, collection: Collection, owner: str | None = None, published: bool = False) -> list[tuple[str, dict]]:
        query, values = "select id, data from app.documents where collection = %s", [collection]
        if owner is not None:
            query, values = query + " and owner = %s", [*values, owner]
        if published:
            query += " and data ->> 'published' is not null"
        with self.pool.connection() as c:
            return c.execute(query, values).fetchall()

    @contextmanager
    def lock(self) -> Iterator[None]:
        """One writer at a time, across every process connected to the database. The thread lock comes first,
        so that waiting threads do not use up the connections the holder needs."""
        with self._lock, self.pool.connection() as c, c.transaction():
            c.execute("select pg_advisory_xact_lock(724100)")
            yield


@lru_cache(maxsize=1)
def _postgres(url: str) -> PostgresStore:
    return PostgresStore(url)


def store() -> Store:
    url = get_settings().database_url
    return _postgres(url) if url else FileStore()
