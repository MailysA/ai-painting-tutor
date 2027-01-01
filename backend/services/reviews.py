"""What painters think of a tutorial once their painting is finished, with a photo of it if they wish (photos.py).

One review per painter and tutorial, which they can change. It appears on the public page only if its author agreed
and the administrator chose to show it; the photo needs its own agreement. A review or a photo changed afterwards has to be
chosen again.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from backend.schemas.account import Account
from backend.schemas.course import Course
from backend.services import accounts, notify, photos, progress_manager, storage
from backend.services.feedback import course_title as _title
from backend.services.store import store
from backend.services.texts import tr


class NotFinishedError(Exception):
    pass


class NotAllowedError(Exception):
    """Its author did not agree to have it on the public page."""


class NoReviewError(Exception):
    """The photo goes with a review: that comes first."""


class TooManyPhotosError(Exception):
    pass


MOST_PHOTOS = 10  # sent for one painting, replaced ones included
MOST_PHOTOS_ACCOUNT = 60  # for all the paintings of an account
MOST_PHOTOS_DAY = 300  # for everybody: the storage is limited, whatever the number of accounts somebody opens


class NewReview(BaseModel):
    rating: int = Field(ge=1, le=5, description="1: disappointed, 5: delighted")
    text: str = Field("", max_length=600)
    public: bool = Field(False, description="The author agrees to see it on the public page, with their first name")
    photo_public: bool = Field(False, description="Same for the photo of their painting")
    lang: Literal["en", "fr"] = "fr"

    @field_validator("text")
    @classmethod
    def trimmed(cls, text: str) -> str:
        return text.strip()


class Review(NewReview):
    id: str
    owner: str | None = None  # account; None in local mode
    course_id: str
    at: datetime
    shown: bool | None = Field(None, description="Choice of the administrator; None: not looked at yet")
    photo: str = Field("", description="Name of the photo, in the folder of the account")
    photos_sent: int = 0


class ShownReview(Review):
    """For the administrator."""
    course_title: str = ""
    name: str = ""
    email: str = ""


class PublicReview(BaseModel):
    """For everybody: nothing that identifies the author beyond their first name."""
    photo: str = ""  # its address under /reviews/public/, when it can be shown
    rating: int
    text: str
    lang: str
    first_name: str
    course_title: str


def _id(course_id: str, owner: str | None) -> str:
    return hashlib.sha256(f"{course_id}/{owner or ''}".encode()).hexdigest()[:32]


def _save(review: Review) -> Review:
    store().put("reviews", review.id, review.model_dump(mode="json"), owner=review.owner)
    return review


def _get(review_id: str) -> Review:
    data = store().get("reviews", review_id) if review_id.isalnum() else None
    if data is None:
        raise storage.NotFoundError(review_id)
    return Review.model_validate(data)


def leave(new: NewReview, course: Course, account: Account | None) -> Review:
    done = progress_manager.get_progress(course.id, account).completed_steps
    if not course.steps or len(done) < len(course.steps):
        raise NotFinishedError
    owner = account.id if account else None
    with store().lock():
        before = mine(course.id, account)
        kept = before.model_dump(include={"photo", "photos_sent"}) if before else {}
        review = _save(Review(**new.model_dump(), **kept, id=_id(course.id, owner), owner=owner, course_id=course.id, at=datetime.now(timezone.utc)))
    notify.tell(tr("mail_review", "fr", rating=review.rating, course=_title(course.id, "fr")),
                [review.text or tr("mail_no_text", "fr"), tr("mail_public", "fr") if review.public else ""], account)
    return review


def add_photo(data: bytes, course: Course, account: Account | None) -> Review:
    """Replaces the photo of the painting. The administrator looks at it again before it can be public."""
    with store().lock():  # counted before the file is even looked at: a refused one counts too
        before = mine(course.id, account)
        if before is None:
            raise NoReviewError
        if before.photos_sent >= MOST_PHOTOS:
            raise TooManyPhotosError
        if account:
            day = f"photos-{datetime.now(timezone.utc).date().isoformat()}"
            today = (store().get("usage", day) or {"photos": 0})["photos"]
            if today >= MOST_PHOTOS_DAY or sum(r.get("photos_sent", 0) for _, r in store().all("reviews", owner=account.id)) >= MOST_PHOTOS_ACCOUNT:
                raise TooManyPhotosError
            store().put("usage", day, {"photos": today + 1})
        _save(before.model_copy(update={"photos_sent": before.photos_sent + 1}))
    name = photos.save(before.owner, data)
    with store().lock():
        now = _get(before.id)
        review = _save(now.model_copy(update={"photo": name, "shown": None}))
    if now.photo:
        photos.delete(now.owner, now.photo)
    notify.tell(tr("mail_photo", "fr", course=_title(course.id, "fr")), [], account)
    return review


def remove_photo(course: Course, account: Account | None) -> None:
    before = mine(course.id, account)
    if before and before.photo:
        photos.delete(before.owner, before.photo)
        with store().lock():
            _save(_get(before.id).model_copy(update={"photo": "", "photo_public": False}))


def photo_of(review: Review | None) -> Path | None:
    return photos.path(review.owner, review.photo) if review and review.photo else None


def get(review_id: str) -> Review:
    return _get(review_id)


def on_public_page(review: Review) -> bool:
    return bool(review.shown and review.public and (review.text or review.photo and review.photo_public))


class Work(BaseModel):
    """A painting this account has finished."""
    course_id: str
    title: str
    at: datetime | None
    rating: int | None = None
    photo: str = ""


def works(account: Account | None, lang: str) -> list[Work]:
    found = []
    for course_id in progress_manager.started_by(account):
        try:
            course = storage.get_course(course_id)
        except storage.NotFoundError:
            continue
        progress = progress_manager.get_progress(course_id, account)
        if course.steps and len(progress.completed_steps) >= len(course.steps):
            review = mine(course_id, account)
            found.append(Work(course_id=course_id, title=_title(course_id, lang), at=progress.updated_at,
                              rating=review.rating if review else None, photo=review.photo if review else ""))
    return sorted(found, key=lambda w: w.at.timestamp() if w.at else 0, reverse=True)


class MyReview(BaseModel):
    course_title: str
    rating: int
    text: str
    at: datetime
    public: bool


def of_account(account_id: str, lang: str) -> list[MyReview]:
    """What this painter sent, the latest first."""
    found = sorted((Review.model_validate(d) for _, d in store().all("reviews", owner=account_id)), key=lambda r: r.at, reverse=True)
    return [MyReview(course_title=_title(r.course_id, lang), rating=r.rating, text=r.text, at=r.at, public=r.public) for r in found]


def mine(course_id: str, account: Account | None) -> Review | None:
    try:
        return _get(_id(course_id, account.id if account else None))
    except storage.NotFoundError:
        return None


def _person(owner: str | None) -> dict[str, str]:
    try:
        return accounts.get(owner).model_dump(include={"name", "email"}) if owner else {}
    except storage.NotFoundError:
        return {}


def everything(lang: str) -> list[ShownReview]:
    """The ones to look at first, then the latest."""
    found = [Review.model_validate(data) for _, data in store().all("reviews")]
    found.sort(key=lambda r: (r.shown is not None, -r.at.timestamp()))
    return [ShownReview(**r.model_dump(), course_title=_title(r.course_id, lang), **_person(r.owner)) for r in found]


def public(lang: str | None, most: int = 6) -> list[PublicReview]:
    chosen = [r for _, data in store().all("reviews") if on_public_page(r := Review.model_validate(data))]
    chosen.sort(key=lambda r: r.at, reverse=True)
    return [PublicReview(rating=r.rating, text=r.text, lang=r.lang, first_name=(_person(r.owner).get("name") or "").split(" ")[0],
                         photo=f"{r.id}/photo?v={r.photo[:8]}" if r.photo and r.photo_public else "", course_title=_title(r.course_id, lang)) for r in chosen[:most]]


def choose(review_id: str, shown: bool) -> Review:
    with store().lock():
        review = _get(review_id)
        if shown and not review.public:
            raise NotAllowedError
        return _save(review.model_copy(update={"shown": shown}))


def delete(review_id: str) -> None:
    review = _get(review_id)
    if review.photo:
        photos.delete(review.owner, review.photo)
    store().delete("reviews", review.id)
