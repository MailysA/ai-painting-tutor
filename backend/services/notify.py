"""Tells the administrator by email that a learner has written something.

The message leaves from the administrator's own mailbox (Gmail with an app password, or any other SMTP server) and
goes to themselves: no other service reads it. Without SMTP_USER and SMTP_PASSWORD nothing is sent. The remark or
the review is already saved when this runs, so a mail that fails is only logged: the learner never sees an error.
"""

from __future__ import annotations

import logging
import smtplib
import ssl
from datetime import date
from email.message import EmailMessage

from backend.config import get_settings
from backend.schemas.account import Account
from backend.services.texts import tr

log = logging.getLogger(__name__)


MOST_A_DAY = 50  # the messages themselves are all saved: the mailbox is only protected from a flood
_sent: dict[date, int] = {}


def _one_line(text: str) -> str:
    """A title or a name written by somebody must not add lines to the headers."""
    return " ".join(text.split())


def tell(subject: str, lines: list[str], author: Account | None) -> bool:
    """In French, the language of the administrator. True when the message left."""
    s = get_settings()
    if not (s.smtp_user and s.smtp_password):
        return False
    today = date.today()
    if _sent.get(today, 0) >= MOST_A_DAY:
        return False
    count = _sent.get(today, 0) + 1
    _sent.clear()
    _sent[today] = count
    mail = EmailMessage()
    mail["Subject"] = _one_line(subject)[:150]
    mail["From"] = s.smtp_user
    mail["To"] = s.feedback_email or s.smtp_user
    who = _one_line(f"{author.name} ({author.email})") if author else ""
    mail.set_content("\n\n".join(x for x in [*lines, who and tr("mail_from", "fr", who=who), tr("mail_where", "fr")] if x))
    try:
        # Sent before answering: online, the server sleeps as soon as the answer has left.
        with smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=8, context=ssl.create_default_context()) as server:
            server.login(s.smtp_user, s.smtp_password.replace(" ", ""))
            server.send_message(mail)
        return True
    except (OSError, smtplib.SMTPException, ValueError) as exc:
        log.warning("The notification could not be sent: %s", type(exc).__name__)  # never the message or the address
        return False
