"""Access control of the backend API.

Two levels: the bearer token proves that the caller is our own frontend; in public mode, the X-Account-Id
header then says for whom it is acting. The frontend sets it from the signed session of the visitor, so
the API must never be reachable with the token by anyone else."""

import hmac

from fastapi import Depends, Header, HTTPException

from backend.config import get_settings
from backend.schemas.account import Account
from backend.schemas.artwork import ArtworkRecord
from backend.schemas.course import Course
from backend.services import accounts, gallery, storage


class RequestBodyTooLarge(Exception):
    pass


class RequestBodyLimitMiddleware:
    """Reject oversized requests before multipart parsing can spool them to disk."""

    def __init__(self, app, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        content_length = next(
            (value for name, value in scope.get("headers", []) if name.lower() == b"content-length"),
            None,
        )
        if content_length:
            try:
                if int(content_length) > self.max_bytes:
                    await self._reject(send)
                    return
            except ValueError:
                pass

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise RequestBodyTooLarge
            return message

        response_started = False

        async def track_send(message):
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, limited_receive, track_send)
        except RequestBodyTooLarge:
            if not response_started:
                await self._reject(send)

    async def _reject(self, send):
        body = b'{"detail":"Request body too large."}'
        await send({"type": "http.response.start", "status": 413, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})


def require_api_token(authorization: str = Header(default="")) -> None:
    expected = get_settings().api_access_token
    if not expected:
        raise HTTPException(503, "Backend API authentication is not configured.")
    supplied = authorization[7:] if authorization.startswith("Bearer ") else ""
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(401, "Invalid or missing API token.")


def current_account(x_account_id: str = Header(default="")) -> Account | None:
    """The signed-in account; None in local mode, where there are no accounts."""
    if get_settings().app_mode == "local":
        return None
    try:
        account = accounts.get(x_account_id)
    except storage.NotFoundError:
        raise HTTPException(401, "Please sign in.")
    if not accounts.is_invited(account):  # removed from the list since
        raise HTTPException(403, "This address is not invited.")
    return account


def optional_account(x_account_id: str = Header(default="")) -> Account | None:
    """None for a visitor who has not signed in: only for what the landing page shows to everyone."""
    return current_account(x_account_id) if x_account_id else None


def require_admin(account: Account | None = Depends(current_account)) -> Account | None:
    """Creating and publishing tutorials. In local mode, the person at the computer is the administrator."""
    if account is not None and not accounts.is_admin(account):
        raise HTTPException(403, "Only an administrator can do this.")
    return account


def owned_course(course_id: str, account: Account | None) -> Course:
    """404 rather than 403 for someone else's course: its existence is not revealed."""
    try:
        course = storage.get_course(course_id)
    except storage.NotFoundError:
        raise HTTPException(404, "Course not found.")
    if account is not None and course.owner != account.id:
        raise HTTPException(404, "Course not found.")
    return course


def owned_artwork(artwork_id: str, account: Account | None) -> ArtworkRecord:
    try:
        artwork = storage.get_artwork(artwork_id)
    except storage.NotFoundError:
        raise HTTPException(404, "Artwork not found.")
    if account is not None and artwork.owner != account.id:
        raise HTTPException(404, "Artwork not found.")
    return artwork


def readable_course(course_id: str, account: Account | None) -> Course:
    """The caller's own course, or a published one as a learner sees it."""
    try:
        course = storage.get_course(course_id)
    except storage.NotFoundError:
        raise HTTPException(404, "Course not found.")
    if account is None or course.owner == account.id:
        return course
    if course.published is None:
        raise HTTPException(404, "Course not found.")
    if gallery.is_locked(course, account) and not accounts.is_admin(account):
        raise HTTPException(403, "This tutorial is not included in your plan.")
    return gallery.for_learner(course, account)
