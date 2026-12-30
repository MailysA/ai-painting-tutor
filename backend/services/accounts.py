"""User accounts of a public deployment (APP_MODE=public).

Signing in is done by Streamlit with an OpenID Connect provider (Google): no password ever reaches this
application. An account is identified by the provider's permanent identifier, never by the email, which
can change hands. One record per account (store.py).
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

from backend.config import get_settings
from backend.schemas.account import Account, SignIn
from backend.schemas.course import CourseStatus
from backend.services import photos, progress_manager, storage
from backend.services.store import store

STUCK_AFTER = timedelta(hours=1)  # a tutorial "running" for longer was interrupted by a restart


class CourseRunningError(Exception):
    pass


class TutorialsPublishedError(Exception):
    pass


def account_id(issuer: str, subject: str) -> str:
    return hashlib.sha256(f"{issuer}|{subject}".encode()).hexdigest()[:32]


def get(account_id_: str) -> Account:
    data = store().get("accounts", account_id_) if account_id_.isalnum() else None
    if data is None:
        raise storage.NotFoundError(account_id_)
    return Account.model_validate(data)


def save(account: Account) -> None:
    store().put("accounts", account.id, account.model_dump(mode="json"))


def sign_in(who: SignIn) -> Account:
    """Opens the account, creating it on the first visit; keeps the name and email up to date."""
    id_ = account_id(who.issuer, who.subject)
    with store().lock():
        try:
            known = get(id_)
        except storage.NotFoundError:
            known = None
        account = (known or Account(id=id_)).model_copy(update={"email": who.email, "email_verified": who.email_verified, "name": who.name})
        if account != known:
            save(account)
        return account


def _listed(who: Account | SignIn, emails: str) -> bool:
    """An address counts only if the provider vouches for it."""
    return who.email_verified and who.email.strip().lower() in {e.strip().lower() for e in emails.split(",") if e.strip()}


def is_admin(account: Account | SignIn) -> bool:
    """Administrators are named by email (ADMIN_EMAILS)."""
    return _listed(account, get_settings().admin_emails)


def is_invited(account: Account | SignIn) -> bool:
    """During a private test, only the addresses of ALLOWED_EMAILS can come in."""
    allowed = get_settings().allowed_emails.strip()
    return allowed in ("", "*") or _listed(account, allowed) or is_admin(account)


def set_paints(account: Account, pigment_ids: list[str]) -> Account:
    with store().lock():
        account = get(account.id).model_copy(update={"pigment_ids": pigment_ids})
        save(account)
        return account


def delete(account_id_: str) -> None:
    """Erases the account with its progress, its remarks, its reviews, its favourites and, for an administrator, its drafts and pictures. Published
    tutorials must be withdrawn first: learners are using them."""
    courses = storage.list_courses(owner=account_id_)
    recent = datetime.now(timezone.utc) - STUCK_AFTER
    if any(c.status in (CourseStatus.pending, CourseStatus.running) and c.created_at > recent for c in courses):
        raise CourseRunningError  # its background job would write the files again
    if any(c.published for c in courses):
        raise TutorialsPublishedError
    for c in courses:
        storage.delete_course(c.id)
    for artwork in storage.list_artworks(owner=account_id_):
        storage.delete_artwork(artwork.id)
    photos.forget(account_id_)  # first: if the bucket cannot be reached, the reviews are still there to try again
    progress_manager.forget(account_id_)
    for written in ("feedback", "reviews", "favourites"):
        for id_, _ in store().all(written, owner=account_id_):
            store().delete(written, id_)
    store().delete("accounts", account_id_)
