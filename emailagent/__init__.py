"""AI email agent: triage, lead capture and reply drafts with human approval."""
from .agent import EmailAgent
from .inbox import fetch_imap, load_json_inbox, parse_raw_email
from .models import Decision, Email, Lead, Triage

__all__ = ["EmailAgent", "Email", "Lead", "Triage", "Decision", "load_json_inbox", "fetch_imap", "parse_raw_email"]
