"""The bank of landscapes an administrator can make tutorials from.

Only public-domain paintings of the Metropolitan Museum of Art, listed in knowledge/landscape_bank.json and
downloaded once by `python -m scripts.met_bank` into BANK_DIR: <id>.jpg and <id>.json (ArtworkSource).
Everything that touches the files is here, so that they can move to a remote storage later.
"""

from __future__ import annotations

from pathlib import Path

from backend.config import get_settings
from backend.schemas.artwork import ArtworkRecord, ArtworkSource
from backend.services import knowledge, storage


def paintings() -> list[ArtworkSource]:
    """The downloaded paintings, in the order of the list."""
    found = []
    for item in knowledge.landscape_bank():
        path = get_settings().bank_dir / f"{item['id']}.json"
        if path.exists() and path.with_suffix(".jpg").exists():
            found.append(ArtworkSource.model_validate_json(path.read_text(encoding="utf-8")))
    return found


def get(bank_id: int) -> ArtworkSource:
    for painting in paintings():
        if painting.bank_id == bank_id:
            return painting
    raise storage.NotFoundError(str(bank_id))


def image_path(bank_id: int) -> Path:
    return get_settings().bank_dir / f"{get(bank_id).bank_id}.jpg"


def to_artwork(bank_id: int, owner: str | None) -> ArtworkRecord:
    """The painting as an artwork of this owner, created once: its analysis and pictures are then reused."""
    source = get(bank_id)
    for record in storage.list_artworks(owner):
        if record.source and record.source.bank_id == bank_id:
            return record
    record = storage.save_artwork(f"{bank_id}.jpg", image_path(bank_id).read_bytes(), owner=owner)
    record.source = source
    storage.update_artwork(record)
    return record
