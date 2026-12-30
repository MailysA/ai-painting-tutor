"""Remarks left by learners on a step of a tutorial, read by the administrator."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from backend.schemas.account import Account
from backend.schemas.course import Course
from backend.services import accounts, gallery, notify, storage
from backend.services.store import store
from backend.services.texts import tr

MAX_WAITING = 40  # remarks not handled yet, per account: enough for a whole tutorial, and stops a flood


class TooManyRemarksError(Exception):
    pass


class NotOpenToRemarksError(Exception):
    pass


class NewRemark(BaseModel):
    step: int = Field(ge=1)
    reason: Literal["instructions", "colours", "picture", "other"] = "other"
    text: str = Field(max_length=1000)
    lang: Literal["en", "fr"] = "fr"

    @field_validator("text")
    @classmethod
    def written(cls, text: str) -> str:
        if not text.strip():
            raise ValueError("The remark is empty")
        return text.strip()


class Remark(NewRemark):
    id: str
    owner: str | None = None  # account; None in local mode
    course_id: str
    step_title: str  # kept as the learner saw it: the tutorial may be rewritten
    at: datetime
    handled: bool = False


class ShownRemark(Remark):
    """For the administrator, with what is needed to answer."""
    course_title: str = ""
    name: str = ""
    email: str = ""


def add(new: NewRemark, course: Course, account: Account | None) -> Remark:
    if course.collection != "masters":
        raise NotOpenToRemarksError
    if new.step > len(course.steps):
        raise ValueError(f"The tutorial has {len(course.steps)} steps")
    owner = account.id if account else None
    remark = Remark(**new.model_dump(), id=uuid.uuid4().hex, owner=owner, course_id=course.id, at=datetime.now(timezone.utc),
                    step_title=gallery.in_language(course, new.lang).steps[new.step - 1].title)
    with store().lock():
        if owner and sum(not r["handled"] for _, r in store().all("feedback", owner=owner)) >= MAX_WAITING:
            raise TooManyRemarksError
        _save(remark)
    title = gallery.in_language(course, "fr").title
    notify.tell(tr("mail_remark", "fr", course=title, step=remark.step), [tr("mail_step", "fr", step=remark.step, title=remark.step_title), remark.text], account)
    return remark


def _save(remark: Remark) -> None:
    store().put("feedback", remark.id, remark.model_dump(mode="json"), owner=remark.owner)


def _get(remark_id: str) -> Remark:
    data = store().get("feedback", remark_id) if remark_id.isalnum() else None
    if data is None:
        raise storage.NotFoundError(remark_id)
    return Remark.model_validate(data)


def course_title(course_id: str, lang: str | None) -> str:
    """Empty when the tutorial no longer exists."""
    try:
        return gallery.in_language(storage.get_course(course_id), lang).title
    except storage.NotFoundError:
        return ""


def everything(lang: str) -> list[ShownRemark]:
    """The remarks still to handle first, then the latest ones."""
    titles: dict[str, str] = {}
    people: dict[str, dict] = {}
    shown = []
    for _, data in store().all("feedback"):
        r = Remark.model_validate(data)
        if r.course_id not in titles:
            titles[r.course_id] = course_title(r.course_id, lang)
        if r.owner and r.owner not in people:
            try:
                people[r.owner] = accounts.get(r.owner).model_dump(include={"name", "email"})
            except storage.NotFoundError:
                people[r.owner] = {}
        shown.append(ShownRemark(**r.model_dump(), course_title=titles[r.course_id], **people.get(r.owner or "", {})))
    return sorted(shown, key=lambda r: (r.handled, -r.at.timestamp()))


class MyRemark(BaseModel):
    course_title: str
    step: int
    text: str
    at: datetime
    handled: bool


def of_account(account_id: str, lang: str) -> list[MyRemark]:
    """What this learner sent, the latest first."""
    found = sorted((Remark.model_validate(d) for _, d in store().all("feedback", owner=account_id)), key=lambda r: r.at, reverse=True)
    return [MyRemark(course_title=course_title(r.course_id, lang), step=r.step, text=r.text, at=r.at, handled=r.handled) for r in found]


def set_handled(remark_id: str, handled: bool) -> Remark:
    with store().lock():
        remark = _get(remark_id).model_copy(update={"handled": handled})
        _save(remark)
        return remark


def delete(remark_id: str) -> None:
    store().delete("feedback", _get(remark_id).id)
