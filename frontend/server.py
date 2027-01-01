"""What the site is started with (`streamlit run frontend/server.py`): app.py behind a guard, for a site open to everyone.

- Security headers on every answer; no other site can show this one in a frame.
- Files: Streamlit keeps what it receives in memory, and accepts it from any visitor, even on a page without an upload
  field. Here only people who are signed in can send one, a few at a time.
- One address cannot take every place: the server holds a limited number of visitors.
- The internal figures of the server are not published.
"""

from __future__ import annotations

import json
import os
from collections import Counter

from starlette.middleware import Middleware
from streamlit import runtime
from streamlit.starlette import App

ONLINE = bool(os.environ.get("K_SERVICE"))  # set by Google Cloud Run
UPLOADS = "/_stcore/upload_file/"
HIDDEN = ("/_stcore/metrics",)
MAX_TABS = 15  # open at once from one address; a family or an office shares one
MAX_KEPT = 3  # files one visitor can have in memory
MAX_KEPT_ALL = 120 * 1024 * 1024  # bytes, for all visitors together
MAX_AT_ONCE = 4  # files being received
HEADERS = {
    "Content-Security-Policy": "frame-ancestors 'self'; object-src 'none'; base-uri 'self'",
    "X-Frame-Options": "SAMEORIGIN",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
} | ({"Strict-Transport-Security": "max-age=31536000"} if ONLINE else {})


def address(scope) -> str:
    """Google adds the real address at the end of X-Forwarded-For; what comes before may be invented by the visitor."""
    forwarded = [v.decode("latin-1") for k, v in scope["headers"] if k == b"x-forwarded-for"]
    if ONLINE and forwarded:
        return forwarded[-1].rsplit(",", 1)[-1].strip()
    return (scope.get("client") or ("?",))[0]


def refusal(session_id: str) -> tuple[int, str] | None:
    """Why this session cannot send a file now; None if it can. In local mode nobody signs in."""
    site = runtime.get_instance()
    found = site._session_mgr.get_active_session_info(session_id)
    if found is None:
        return 400, "Unknown session"
    if ONLINE and not (found.session._user_info or {}).get("is_logged_in"):
        return 403, "Sign in first"
    kept = site.uploaded_file_mgr.file_storage
    everything = [f for files in list(kept.values()) for f in list(files.values())]
    if len(kept.get(session_id, {})) >= MAX_KEPT or sum(len(f.data) for f in everything) >= MAX_KEPT_ALL:
        return 429, "Too many files"
    return None


class Guard:
    def __init__(self, app):
        self.app = app
        self.tabs: Counter[str] = Counter()
        self.receiving = 0

    async def __call__(self, scope, receive, send):
        if scope["type"] == "websocket":
            return await self._tab(scope, receive, send)
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def with_headers(message):
            if message["type"] == "http.response.start":
                ours = {k.lower().encode(): v.encode() for k, v in HEADERS.items()}
                message = message | {"headers": [h for h in message.get("headers", []) if h[0].lower() not in ours] + list(ours.items())}
            await send(message)

        path = scope["path"].rstrip("/")
        if path in HIDDEN:
            return await self._answer(with_headers, 404, "Not found")
        if scope["method"] == "PUT" and path.startswith(UPLOADS):
            problem = (429, "Too many files") if self.receiving >= MAX_AT_ONCE else refusal(path.removeprefix(UPLOADS).split("/")[0])
            if problem:
                return await self._answer(with_headers, *problem)
            self.receiving += 1
            try:
                return await self.app(scope, receive, with_headers)
            finally:
                self.receiving -= 1
        await self.app(scope, receive, with_headers)

    async def _tab(self, scope, receive, send):
        who = address(scope)
        if self.tabs[who] >= MAX_TABS:
            await receive()  # websocket.connect
            return await send({"type": "websocket.close", "code": 1008})
        self.tabs[who] += 1
        try:
            await self.app(scope, receive, send)
        finally:
            self.tabs[who] -= 1
            if not self.tabs[who]:
                del self.tabs[who]

    @staticmethod
    async def _answer(send, status: int, text: str) -> None:
        body = json.dumps({"detail": text}).encode()
        await send({"type": "http.response.start", "status": status, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})


app = App("app.py", middleware=[Middleware(Guard)])
