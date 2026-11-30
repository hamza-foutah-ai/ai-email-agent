import csv
import json
from email.message import EmailMessage
from pathlib import Path

from emailagent import Email, EmailAgent, load_json_inbox, parse_raw_email
from emailagent.models import Triage
from emailagent.policy import needs_human
from emailagent.triage import rule_based_triage, triage

INBOX = Path(__file__).parent.parent / "data" / "inbox"


class ScriptedLLM:
    """Returns canned replies so we can test the Claude code path offline."""

    def __init__(self, replies):
        self.replies = list(replies)

    def complete(self, system, user):
        return self.replies.pop(0)


def by_id(decisions):
    return {d.email.id: d for d in decisions}


def test_demo_run_categorizes_sample_inbox(tmp_path):
    decisions = by_id(EmailAgent().run(load_json_inbox(INBOX), tmp_path))
    assert decisions["001_quote_ar"].triage.category == "sales_lead"
    assert decisions["001_quote_ar"].triage.language == "ar"
    assert decisions["002_quote_en"].triage.category == "sales_lead"
    assert decisions["003_complaint_ar"].triage.category == "complaint"
    assert decisions["004_support_en"].triage.category == "support"
    assert decisions["005_invoice_ar"].triage.category == "invoice"
    assert decisions["006_spam"].triage.category == "spam"


def test_complaints_and_urgent_go_to_human(tmp_path):
    decisions = by_id(EmailAgent().run(load_json_inbox(INBOX), tmp_path))
    assert decisions["003_complaint_ar"].needs_human
    assert decisions["004_support_en"].needs_human  # "urgent"
    assert not decisions["006_spam"].needs_human and decisions["006_spam"].draft == ""


def test_arabic_email_gets_arabic_draft(tmp_path):
    d = by_id(EmailAgent().run(load_json_inbox(INBOX), tmp_path))["001_quote_ar"]
    assert "شكراً" in d.draft


def test_outputs_written(tmp_path):
    EmailAgent().run(load_json_inbox(INBOX), tmp_path)
    rows = list(csv.DictReader((tmp_path / "leads.csv").open(encoding="utf-8-sig")))
    assert {r["email_id"] for r in rows} == {"001_quote_ar", "002_quote_en"}
    assert rows[0]["phone"].startswith("+966")
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["total"] == 6 and report["leads"] == 2
    assert not (tmp_path / "drafts" / "006_spam.md").exists()


def test_claude_path_parses_json_and_validates():
    reply = '```json\n{"category":"sales_lead","urgency":"low","language":"en","summary":"wants demo",' \
            '"lead":{"name":"Sara","company":"BlueWave","phone":"","interest":"training"},"confidence":0.95}\n```'
    t = triage(Email("x", "s", "subj", "body"), ScriptedLLM([reply]))
    assert t.category == "sales_lead" and t.lead.company == "BlueWave" and t.confidence == 0.95


def test_bad_llm_output_falls_back_and_forces_review():
    email = Email("x", "a@b.c", "Price please", "We are interested in a quote")
    t = triage(email, ScriptedLLM(["sorry, I cannot help"]))
    assert t.category == "sales_lead" and t.confidence <= 0.5
    assert needs_human(t, email.body)[0]


def test_unknown_category_is_made_safe():
    t = Triage("weird", "extreme", "fr", "x", confidence=3).validate()
    assert (t.category, t.urgency, t.language, t.confidence) == ("other", "medium", "en", 0.5)


def test_refund_word_always_needs_human():
    t = rule_based_triage(Email("x", "a", "Question", "Can I get a refund?"))
    assert needs_human(t, "Can I get a refund?")[0]


def test_parse_raw_arabic_email():
    msg = EmailMessage()
    msg["From"] = "أحمد <a@x.example>"
    msg["Subject"] = "طلب عرض سعر"
    msg.set_content("نرغب في عرض سعر")
    e = parse_raw_email(msg.as_bytes(), "7")
    assert e.subject == "طلب عرض سعر" and "عرض سعر" in e.body and "أحمد" in e.sender
