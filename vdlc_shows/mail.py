"""Send a show's email (the day's stories, or a finished episode) when the mail settings are there.

Environment: MAIL_USERNAME, MAIL_PASSWORD (for Gmail, an app password), MAIL_TO, and optional MAIL_SERVER (default smtp.gmail.com)
and MAIL_PORT (default 465, SSL). Without them, or with wrong ones, it says so and the show goes on: GitHub's own email about the
issue is the notification then.
"""
from __future__ import annotations

import mimetypes
import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

from .report import warning
from .settings import Show

LIMIT = 17 * 1024 * 1024   # Gmail takes 25 MB, and attachments grow by a third on the way


def html(text: str) -> str:
    try:
        import markdown
    except ImportError:
        from html import escape
        return f"<pre style='white-space:pre-wrap;font-family:sans-serif'>{escape(text)}</pre>"
    return markdown.markdown(text.replace("<details>", '<details markdown="1">'), extensions=["extra"])   # else the script inside stays unformatted


def message(subject: str, body: str, files: list[Path], sender: str, to: str) -> EmailMessage:
    """The email, in plain text and formatted. Files that would take it past the limit are left out and named."""
    chosen, left_out, size = [], [], 0
    for path in files:
        if not path.is_file():
            continue
        if size + path.stat().st_size >= LIMIT:
            left_out.append(path.name)
            continue
        size += path.stat().st_size
        chosen.append(path)
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S).strip()   # the markers are for the next run
    if left_out:
        print(f"mail: too large to attach: {', '.join(left_out)}")
        body += "\n\n*Too large to attach (download them from the run's artifacts):* " + ", ".join(left_out)
    out = EmailMessage()
    out["Subject"], out["From"], out["To"] = " ".join(subject.split()), sender, to
    out.set_content(body)
    out.add_alternative(html(body), subtype="html")
    for path in chosen:
        kind, _, subtype = (mimetypes.guess_type(path.name)[0] or "application/octet-stream").partition("/")
        out.add_attachment(path.read_bytes(), maintype=kind, subtype=subtype, filename=path.name)
    return out


def send(show: Show, subject: str, body_file: Path, files: list[Path]) -> bool:
    """True when the email went out. Only a missing body file is an error: no setting and no mail server stops the show."""
    body = body_file.read_text(encoding="utf-8")
    user, password, to = (os.environ.get(name, "").strip() for name in ("MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO"))
    if not (user and password and to):
        print("mail: skipped (MAIL_USERNAME, MAIL_PASSWORD and MAIL_TO are not all set)")
        return False
    try:
        email = message(subject, body, files, user, to)
        server, port = os.environ.get("MAIL_SERVER", "").strip() or "smtp.gmail.com", int(os.environ.get("MAIL_PORT", "").strip() or 465)
        with smtplib.SMTP_SSL(server, port, context=ssl.create_default_context(), timeout=60) as smtp:
            smtp.login(user, password)
            smtp.send_message(email)
    except Exception as error:   # a bad address, port, password or server
        why = f"{type(error).__name__} {getattr(error, 'smtp_code', '')}".strip()   # not its words: they can repeat a secret
        warning(f"{show.name} mail", f"not sent ({why}). Check the MAIL_* secrets.")
        return False
    print(f"mail: sent, with {len(list(email.iter_attachments()))} attachment(s)")
    return True
