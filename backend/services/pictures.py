"""A lasting copy of the pictures in a private Supabase Storage bucket (optional).

The pictures are always worked on as files under DATA_DIR. With SUPABASE_URL and SUPABASE_SECRET_KEY, they are also
sent to the bucket under the same names, and come back from it when the disk does not have them (a new server).
Visitors never reach the bucket: the API checks who asks, then serves the file.
"""

from __future__ import annotations

import logging
import mimetypes
import shutil
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import httpx

from backend.config import get_settings

log = logging.getLogger(__name__)

BUCKET = "pictures"
PAGE = 1000
WORKERS = 6
RECORDS = {"record.json", "course.json", "progress.json"}  # kept by store.py, they never go to the bucket
_restoring = threading.Lock()


class PictureStorageError(RuntimeError):
    """The bucket could not be reached or refused a request."""


class Bucket:
    def __init__(self, url: str, key: str, transport: httpx.BaseTransport | None = None):
        headers = {"apikey": key}
        if key.startswith("eyJ"):  # former "service_role" keys are tokens; the "sb_secret_" ones are not
            headers["Authorization"] = f"Bearer {key}"
        self.http = httpx.Client(base_url=f"{url.rstrip('/')}/storage/v1", headers=headers, timeout=60,
                                 transport=transport or httpx.HTTPTransport(retries=2))

    def _call(self, method: str, path: str, **kwargs) -> httpx.Response:
        for attempt in (1, 2, 3):
            try:
                r = self.http.request(method, path, **kwargs)
            except httpx.HTTPError as exc:
                error = type(exc).__name__
            else:
                if r.is_success:
                    return r
                error = f"{r.status_code} {r.text[:200]}"
                if r.status_code < 500 and r.status_code != 429:
                    break
        raise PictureStorageError(f"Supabase Storage, {method} {path}: {error}")

    def create(self) -> None:
        """Creates the private bucket if it does not exist."""
        if BUCKET not in {b["name"] for b in self._call("GET", "/bucket").json()}:
            self._call("POST", "/bucket", json={"id": BUCKET, "name": BUCKET, "public": False})

    def sizes(self, folder: str) -> dict[str, int]:
        """{full name: bytes} of every file under a folder."""
        found, offset = {}, 0
        while True:
            page = self._call("POST", f"/object/list/{BUCKET}", json={"prefix": folder, "limit": PAGE, "offset": offset}).json()
            for entry in page:
                name = f"{folder}/{entry['name']}"
                if entry.get("id") is None:  # a folder
                    found |= self.sizes(name)
                else:
                    found[name] = entry["metadata"]["size"]
            if len(page) < PAGE:
                return found
            offset += PAGE

    def upload(self, name: str, file: Path) -> None:
        kind = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        self._call("POST", f"/object/{BUCKET}/{quote(name)}", content=file.read_bytes(),
                   headers={"content-type": kind, "x-upsert": "true"})

    def download(self, name: str) -> bytes:
        return self._call("GET", f"/object/{BUCKET}/{quote(name)}").content

    def delete(self, names: list[str]) -> None:
        for i in range(0, len(names), PAGE):
            self._call("DELETE", f"/object/{BUCKET}", json={"prefixes": names[i:i + PAGE]})


@lru_cache(maxsize=1)
def _bucket(url: str, key: str) -> Bucket:
    return Bucket(url, key)


def bucket() -> Bucket | None:
    s = get_settings()
    return _bucket(s.supabase_url, s.supabase_secret_key) if s.supabase_url and s.supabase_secret_key else None


def _files(folder: str) -> list[Path]:
    return [f for f in sorted((get_settings().data_dir / folder).rglob("*")) if f.is_file() and f.name not in RECORDS]


def missing(folder: str) -> list[tuple[str, Path]]:
    """Files of a folder of DATA_DIR that the bucket does not have, or has with another size."""
    root, there = get_settings().data_dir, bucket().sizes(folder)
    files = [(f.relative_to(root).as_posix(), f) for f in _files(folder)]
    return [(name, f) for name, f in files if there.get(name) != f.stat().st_size]


def save(folder: str) -> int:
    """Sends what the bucket lacks. Returns how many files were sent."""
    if bucket() is None:
        return 0
    files = missing(folder)
    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(lambda f: bucket().upload(*f), files))
    return len(files)


def try_save(folder: str) -> None:
    """Same, but never loses work already done: the files stay on the disk and are sent at publication,
    or by `python -m scripts.to_storage --write`."""
    try:
        save(folder)
    except PictureStorageError:
        log.exception("Pictures of %s are only on this disk", folder)


def restore(folder: str) -> None:
    """Brings a folder back from the bucket when the disk does not have it: all of it, or nothing."""
    root = get_settings().data_dir
    if bucket() is None or _files(folder):
        return
    with _restoring:
        if _files(folder):
            return
        names = list(bucket().sizes(folder))
        if not names:
            return
        tmp = root / "tmp" / uuid.uuid4().hex
        try:
            def fetch(name: str) -> None:
                target = tmp / Path(name).relative_to(folder)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(bucket().download(name))

            with ThreadPoolExecutor(WORKERS) as pool:
                list(pool.map(fetch, names))
            (root / folder).parent.mkdir(parents=True, exist_ok=True)
            if (root / folder).exists():  # it holds a record, or an empty folder
                for f in list(tmp.iterdir()):
                    f.rename(root / folder / f.name)
            else:
                tmp.rename(root / folder)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def restore_file(name: str) -> None:
    """One picture added to the bucket after its folder was brought back; nothing if the bucket lacks it."""
    root = get_settings().data_dir
    if bucket() is None or name not in bucket().sizes(name.rpartition("/")[0]):
        return
    tmp = root / "tmp" / uuid.uuid4().hex
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(bucket().download(name))
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    tmp.replace(root / name)


def delete(folder: str) -> None:
    if bucket() is not None and (names := list(bucket().sizes(folder))):
        bucket().delete(names)
