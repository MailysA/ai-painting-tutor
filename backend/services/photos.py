"""Photos that painters take of their finished painting. A file sent by a stranger is never trusted:

- only JPEG, PNG and WebP are even tried, whatever the name or the announced type says;
- its dimensions are read before anything is decoded, and one photo is decoded at a time;
- the file received is thrown away: a new, smaller JPEG is made from its pixels. Nothing hidden in the file survives,
  nor the place and the date the phone wrote in it;
- the name is random, in a folder of the account; nothing sent by the painter is used in a path;
- the bucket is private: only the API serves a photo, after checking who asks (backend/api/reviews.py).
"""

from __future__ import annotations

import io
import shutil
import threading
import uuid
from pathlib import Path

from PIL import Image, ImageOps

from backend.config import get_settings
from backend.services import pictures

FORMATS = ("JPEG", "PNG", "WEBP")
MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = {"JPEG": 60_000_000, "MPO": 60_000_000, "PNG": 25_000_000, "WEBP": 25_000_000}
# A JPEG can be decoded at a reduced size. MPO: a JPEG followed by a second view, as many phones write; only the first is read.
MIN_SIDE = 200
SIDE = 1600
_one_at_a_time = threading.Lock()


class BadPhotoError(ValueError):
    """Not a photo the app accepts."""


def clean(data: bytes) -> bytes:
    """A new JPEG with nothing but the pixels of the photo."""
    if len(data) > MAX_BYTES:
        raise BadPhotoError("too large")
    try:
        with _one_at_a_time, Image.open(io.BytesIO(data), formats=FORMATS) as img:
            w, h = img.size
            if w * h > MAX_PIXELS[img.format] or min(w, h) < MIN_SIDE or max(w, h) > 12 * min(w, h) or img.format != "MPO" and getattr(img, "n_frames", 1) > 1:
                raise BadPhotoError("size")
            img.draft("RGB", (SIDE, SIDE))
            img.load()
            photo = ImageOps.exif_transpose(img)
            if photo.mode in ("RGBA", "LA", "P", "PA"):
                photo = photo.convert("RGBA")
                photo = Image.alpha_composite(Image.new("RGBA", photo.size, "white"), photo)
            photo = photo.convert("RGB")
            photo.thumbnail((SIDE, SIDE), Image.Resampling.LANCZOS)
            blank = Image.new("RGB", photo.size)  # a picture without the "info" of the first one
            blank.paste(photo)
    except BadPhotoError:
        raise
    except Exception as exc:  # a broken file can make a decoder fail in many ways
        raise BadPhotoError("unreadable") from exc
    out = io.BytesIO()
    blank.save(out, format="JPEG", quality=86, optimize=True)
    return out.getvalue()


def _folder(owner: str | None) -> str:
    owner = owner or "local"
    if not owner.isalnum():
        raise BadPhotoError("owner")
    return f"photos/{owner}"


def path(owner: str | None, name: str) -> Path | None:
    """The file of a photo, brought back from the bucket if this disk does not have it."""
    if not name.isalnum():
        return None
    relative = f"{_folder(owner)}/{name}.jpg"
    file = get_settings().data_dir / relative
    if not file.exists():
        pictures.restore_file(relative)
    return file if file.exists() else None


def save(owner: str | None, data: bytes) -> str:
    """Keeps a cleaned photo and returns its name. Raises PictureStorageError if the bucket refuses it."""
    photo, name = clean(data), uuid.uuid4().hex
    relative = f"{_folder(owner)}/{name}.jpg"
    file = get_settings().data_dir / relative
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(photo)
    if (bucket := pictures.bucket()) is not None:
        try:
            bucket.upload(relative, file)
        except pictures.PictureStorageError:
            file.unlink(missing_ok=True)
            raise
    return name


def delete(owner: str | None, name: str) -> None:
    relative = f"{_folder(owner)}/{name}.jpg"
    if (bucket := pictures.bucket()) is not None:
        bucket.delete([relative])
    (get_settings().data_dir / relative).unlink(missing_ok=True)


def forget(owner: str) -> None:
    """Every photo of an account that is being erased."""
    pictures.delete(_folder(owner))
    shutil.rmtree(get_settings().data_dir / _folder(owner), ignore_errors=True)
