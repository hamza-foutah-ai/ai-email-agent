"""Read emails from a JSON folder (demo) or a real mailbox over IMAP."""
import email as email_lib
import imaplib
import json
from email.header import decode_header, make_header
from pathlib import Path

from .models import Email


def load_json_inbox(folder: str | Path) -> list[Email]:
    emails = []
    for path in sorted(Path(folder).glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        emails.append(Email(id=path.stem, **data))
    return emails


def parse_raw_email(raw: bytes, msg_id: str) -> Email:
    """Turn a raw RFC 822 message into an Email (handles Arabic encoded headers)."""
    msg = email_lib.message_from_bytes(raw)
    body = ""
    parts = msg.walk() if msg.is_multipart() else [msg]
    for part in parts:
        if part.get_content_type() == "text/plain" and not part.get_filename():
            payload = part.get_payload(decode=True) or b""
            body = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
            break
    return Email(
        id=msg_id,
        sender=str(make_header(decode_header(msg.get("From", "")))),
        subject=str(make_header(decode_header(msg.get("Subject", "")))),
        body=body.strip(),
        received=msg.get("Date", ""),
    )


def fetch_imap(host: str, user: str, password: str, folder: str = "INBOX", limit: int = 20) -> list[Email]:
    """Read the latest unread emails. Read-only: messages are not marked or deleted."""
    with imaplib.IMAP4_SSL(host) as box:
        box.login(user, password)
        box.select(folder, readonly=True)
        _, data = box.search(None, "UNSEEN")
        ids = data[0].split()[-limit:]
        emails = []
        for msg_id in ids:
            _, msg_data = box.fetch(msg_id, "(RFC822)")
            emails.append(parse_raw_email(msg_data[0][1], msg_id.decode()))
        return emails
