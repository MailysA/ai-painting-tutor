"""The paintings each account likes, with or without a tutorial yet: they tell the administrator what to publish next.

A painting keeps its key when its tutorial is published (gallery.painting_key), so its hearts are never lost.
"""

from __future__ import annotations

import re
from collections import Counter

from backend.schemas.account import Account
from backend.services.store import store

KEY = re.compile(r"met-\d{1,9}|[0-9a-f]{32}")
MOST = 300  # per account
LOCAL = "local"  # in local mode, where there are no accounts


class UnknownPaintingError(Exception):
    pass


def of(account: Account | None) -> list[str]:
    return (store().get("favourites", account.id if account else LOCAL) or {}).get("paintings", [])


def mark(painting: str, liked: bool, account: Account | None) -> list[str]:
    if not KEY.fullmatch(painting):
        raise UnknownPaintingError(painting)
    owner = account.id if account else LOCAL
    with store().lock():
        kept = [p for p in of(account) if p != painting] + [painting] * liked
        if len(kept) > MOST:
            raise UnknownPaintingError(painting)
        store().put("favourites", owner, {"owner": owner, "paintings": kept}, owner=owner)
    return kept


def count() -> dict[str, int]:
    """How many accounts like each painting, the most liked first."""
    return dict(Counter(p for _, data in store().all("favourites") for p in data["paintings"]).most_common())
