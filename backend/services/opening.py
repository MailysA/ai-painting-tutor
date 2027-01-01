"""The hours the site has been running this month. Past MONTHLY_HOURS_LIMIT it closes until the 1st, so that the bill
does not depend on the number of visitors. Cloud Run counts the time during which at least one page is open."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from backend.config import get_settings
from backend.services.store import store

GOOGLE = ZoneInfo("America/Los_Angeles")  # the free hours start again at midnight there


class Opening(BaseModel):
    open: bool
    hours: float
    limit: float  # 0: none


def add(seconds: float) -> Opening:
    """Counts some more running time, and says whether the site may stay open."""
    limit, month = get_settings().monthly_hours_limit, f"hours-{datetime.now(GOOGLE):%Y-%m}"
    with store().lock():
        total = (store().get("usage", month) or {"seconds": 0})["seconds"] + seconds
        if seconds:
            store().put("usage", month, {"seconds": round(total, 1)})
    return Opening(open=not limit or total < limit * 3600, hours=round(total / 3600, 2), limit=limit)
