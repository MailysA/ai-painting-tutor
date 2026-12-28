"""User accounts of a public deployment (APP_MODE=public).

Signing in is done by Streamlit with an OpenID Connect provider (Google): no password ever reaches this
application. An account is identified by the provider's permanent identifier, never by the email, which
can change hands. One file per account: data/accounts/<id>.json.
"""

from __future__ import annotations

import hashlib
import shutil
import threading
from datetime import datetime, timedelta, timezone

from backend.config import get_settings
from backend.schemas.account import Account, SignIn
from backend.schemas.course import CourseStatus
from backend.services import progress_manager, storage

_lock = threading.Lock()
STUCK_AFTER = timedelta(hours=1)  # a tutorial "running" for longer was interrupted by a restart


class CourseRunningError(Exception):
    pass


class TutorialsPublishedError(Exception):
    pass


def account_id(issuer: str, subject: str) -> str:
    return hashlib.sha256(f"{issuer}|{subject}".encode()).hexdigest()[:32]


def _path(account_id_: str):
    if not account_id_.isalnum():
        raise storage.NotFoundError(account_id_)
    return get_settings().data_dir / "accounts" / f"{account_id_}.json"


def get(account_id_: str) -> Account:
    p = _path(account_id_)
    if not p.exists():
        raise storage.NotFoundError(account_id_)
    return Account.model_validate_json(p.read_text(encoding="utf-8"))


def sign_in(who: SignIn) -> Account:
    """Opens the account, creating it on the first visit; keeps the name and email up to date."""
    id_ = account_id(who.issuer, who.subject)
    with _lock:
        try:
            known = get(id_)
        except storage.NotFoundError:
            known = None
        account = (known or Account(id=id_)).model_copy(update={"email": who.email, "email_verified": who.email_verified, "name": who.name})
        if account != known:
            storage.write_atomic(_path(id_), account.model_dump_json(indent=2))
        return account


def is_admin(account: Account) -> bool:
    """Administrators are named by email (ADMIN_EMAILS), only if the provider vouches for the address."""
    allowed = {e.strip().lower() for e in get_settings().admin_emails.split(",") if e.strip()}
    return account.email_verified and account.email.strip().lower() in allowed


def set_paints(account: Account, pigment_ids: list[str]) -> Account:
    with _lock:
        account = get(account.id).model_copy(update={"pigment_ids": pigment_ids})
        storage.write_atomic(_path(account.id), account.model_dump_json(indent=2))
        return account


def delete(account_id_: str) -> None:
    """Erases the account with its progress and, for an administrator, its drafts and pictures. Published
    tutorials must be withdrawn first: learners are using them."""
    courses = storage.list_courses(owner=account_id_)
    recent = datetime.now(timezone.utc) - STUCK_AFTER
    if any(c.status in (CourseStatus.pending, CourseStatus.running) and c.created_at > recent for c in courses):
        raise CourseRunningError  # its background job would write the files again
    if any(c.published for c in courses):
        raise TutorialsPublishedError
    for c in courses:
        shutil.rmtree(storage.course_dir(c.id), ignore_errors=True)
    for artwork in storage.list_artworks(owner=account_id_):
        shutil.rmtree(storage.artwork_dir(artwork.id), ignore_errors=True)
    progress_manager.forget(account_id_)
    with _lock:
        _path(account_id_).unlink(missing_ok=True)
