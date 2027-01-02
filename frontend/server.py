"""What the site is started with (`streamlit run frontend/server.py`): app.py behind a guard, for a site open to everyone.

- Security headers on every answer; no other site can show this one in a frame.
- Files: Streamlit keeps what it receives in memory, and accepts it from any visitor, even on a page without an upload
  field. Here only people who are signed in can send one, a few at a time.
- One address cannot take every place: the server holds a limited number of visitors.
- A page left open is paid for: a line that says nothing for a while is closed (the page itself pauses first, pause.js).
- The time spent running is counted. Past the monthly limit (backend/services/opening.py) the site closes until the 1st.
- Signing in only works on the address of the site: a visitor of the old one is sent to it.
- The internal figures of the server are not published.
- The privacy policy and the terms have their own address, which Google asks for. They stay readable while the site is closed.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from starlette.middleware import Middleware
from streamlit import runtime
from streamlit.starlette import App

log = logging.getLogger(__name__)
ONLINE = bool(os.environ.get("K_SERVICE"))  # set by Google Cloud Run
SITE = os.environ.get("SITE_URL", "").rstrip("/")  # https://www.example.org; empty: the address given by Google
UPLOADS = "/_stcore/upload_file/"
HIDDEN = ("/_stcore/metrics",)
LEGAL = {"/confidentialite": ("privacy", "Confidentialité"), "/privacy": ("privacy", "Privacy policy"),
         "/conditions": ("terms", "Conditions d’utilisation"), "/terms": ("terms", "Terms of service")}
MAX_TABS = 15  # open at once from one address; a family or an office shares one
MAX_KEPT = 3  # files one visitor can have in memory
MAX_KEPT_ALL = 120 * 1024 * 1024  # bytes, for all visitors together
MAX_AT_ONCE = 4  # files being received
IDLE_S = float(os.environ.get("PAUSE_MINUTES", 15)) * 60 + 60  # a minute after the page has paused itself
COUNT_EVERY_S = 60
LOOK_S = 15  # how often an open line is checked
ASK_AGAIN_S = 300  # once closed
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


class Meter:
    """Running time: from the first request to the last one, those that overlap counted once."""

    def __init__(self):
        self.busy, self.since, self.waiting = 0, 0.0, 0.0
        self.open, self.asked = True, 0.0
        self.lock = asyncio.Lock()
        if started := os.environ.get("STARTED_AT"):  # the start of the server, and its stop, are paid too
            self.waiting = min(180.0, max(0.0, time.time() - float(started))) + 25

    def _gather(self) -> None:
        now = time.monotonic()
        if self.busy:
            self.waiting += now - self.since
        self.since = now

    def enter(self) -> None:
        self._gather()
        self.busy += 1

    def leave(self) -> None:
        self._gather()
        self.busy -= 1

    async def update(self) -> bool:
        """Sends the time not counted yet, now and then. True while the site may stay open."""
        async with self.lock:
            self._gather()
            quiet = time.monotonic() - self.asked
            if self.asked and (quiet < ASK_AGAIN_S if not self.open else self.waiting < COUNT_EVERY_S):
                return self.open
            sent = self.waiting
            try:
                async with httpx.AsyncClient(timeout=10) as api:
                    r = await api.post(f"{os.environ['API_URL']}/opening", json={"seconds": round(sent, 1)},
                                       headers={"Authorization": f"Bearer {os.environ['API_ACCESS_TOKEN']}"})
                    r.raise_for_status()
                self.open, self.waiting = r.json()["open"], self.waiting - sent
            except (httpx.HTTPError, KeyError, ValueError) as exc:  # the time is kept and sent again
                log.warning("The running time could not be counted: %s", type(exc).__name__)
            self.asked = time.monotonic()
            return self.open


MONTHS = {"fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
          "en": "January February March April May June July August September October November December".split()}


def closed_page() -> bytes:
    now = datetime.now(ZoneInfo("America/Los_Angeles"))  # same month as backend/services/opening.py
    month = (now.replace(day=1) + timedelta(days=32)).month - 1
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>AI Painting Tutor</title>
<body style="margin:0;min-height:100vh;display:grid;place-content:center;text-align:center;padding:24px;box-sizing:border-box;background:#FCF8F0;color:#17193A;font:1.15rem/1.6 system-ui,sans-serif">
<h1 style="font-size:2.2rem;line-height:1.15;margin:0 0 .6rem">L’atelier rouvre le 1er {MONTHS["fr"][month]}</h1>
<p style="margin:0 auto;max-width:32rem">Vous avez été nombreux à peindre ce mois-ci. Votre progression et vos photos sont bien gardées. À très vite !</p>
<p lang="en" style="margin:1.6rem auto 0;max-width:32rem;color:#55566F">The studio opens again on {MONTHS["en"][month]} 1st. Your progress and your photos are safe.</p></body></html>""".encode()


def legal_page(name: str, title: str) -> bytes:
    """privacy.html (to be updated whenever the site keeps something new) or terms.html, inside legal.html."""
    here, email = Path(__file__).parent, os.environ.get("CONTACT_EMAIL", "")
    page = (here / "legal.html").read_text(encoding="utf-8").replace("{title}", title)
    page = page.replace("{content}", (here / f"{name}.html").read_text(encoding="utf-8"))
    known = re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", email)
    words = {"privacy": {"fr": ", en écrivant à", "en": ", by writing to"}, "terms": {"fr": " et nous écrire à", "en": " and write to us at"}}[name]
    for lang, before in words.items():
        page = page.replace(f"{{contact_{lang}}}", f'{before} <a href="mailto:{email}">{email}</a>' if known else "")
    return page.encode()


class Guard:
    def __init__(self, app):
        self.app = app
        self.tabs: Counter[str] = Counter()
        self.receiving = 0
        self.meter: Meter | None = None

    async def __call__(self, scope, receive, send):
        if not ONLINE or scope["type"] not in ("http", "websocket"):
            return await self._serve(scope, receive, send, None)
        if self.meter is None:
            self.meter = Meter()
        self.meter.enter()
        try:
            await self._serve(scope, receive, send, self.meter)
        finally:
            self.meter.leave()

    async def _serve(self, scope, receive, send, meter: Meter | None):
        if scope["type"] == "websocket":
            return await self._tab(scope, receive, send, meter)
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def with_headers(message):
            if message["type"] == "http.response.start":
                ours = {k.lower().encode(): v.encode() for k, v in HEADERS.items()}
                message = message | {"headers": [h for h in message.get("headers", []) if h[0].lower() not in ours] + list(ours.items())}
            await send(message)

        path = scope["path"].rstrip("/")
        if ONLINE and SITE and scope["method"] in ("GET", "HEAD") and not path.startswith("/_stcore"):
            host = next((v.decode("latin-1").lower() for k, v in scope["headers"] if k == b"host"), "")
            if host != SITE.removeprefix("https://"):
                query = scope.get("query_string", b"")
                there = SITE.encode() + (scope.get("raw_path") or b"/") + (b"?" + query if query else b"")
                await with_headers({"type": "http.response.start", "status": 307, "headers": [(b"location", there), (b"cache-control", b"no-store"), (b"content-length", b"0")]})
                return await send({"type": "http.response.body", "body": b""})
        if path in LEGAL:
            return await self._answer(with_headers, 200, legal_page(*LEGAL[path]), b"text/html; charset=utf-8")
        if meter and path != "/_stcore/health" and not await meter.update():
            return await self._answer(with_headers, 503, closed_page(), b"text/html; charset=utf-8")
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

    async def _tab(self, scope, receive, send, meter: Meter | None):
        who = address(scope)
        if self.tabs[who] >= MAX_TABS or meter and not await meter.update():
            await receive()  # websocket.connect
            return await send({"type": "websocket.close", "code": 1008})
        self.tabs[who] += 1
        try:
            await self.app(scope, self._listen(receive, send, meter) if meter else receive, send)
        finally:
            self.tabs[who] -= 1
            if not self.tabs[who]:
                del self.tabs[who]

    @staticmethod
    def _listen(receive, send, meter: Meter):
        """receive, which hangs up when the visitor has been silent for too long or when the site closes."""
        async def listen():
            quiet_since, message = time.monotonic(), asyncio.ensure_future(receive())
            try:
                while True:
                    done, _ = await asyncio.wait({message}, timeout=LOOK_S)
                    if done:
                        return message.result()
                    if time.monotonic() - quiet_since >= IDLE_S or not await meter.update():
                        await send({"type": "websocket.close", "code": 1001})
                        return {"type": "websocket.disconnect", "code": 1001}
            finally:
                message.cancel()
        return listen

    @staticmethod
    async def _answer(send, status: int, text: str | bytes, kind: bytes = b"application/json") -> None:
        body = text if isinstance(text, bytes) else json.dumps({"detail": text}).encode()
        await send({"type": "http.response.start", "status": status, "headers": [(b"content-type", kind), (b"cache-control", b"no-store"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})


app = App("app.py", middleware=[Middleware(Guard)])
