"""The email agent: triage -> policy -> draft -> outputs for the team.

It never sends email by itself. Every draft goes to an outbox folder,
and sensitive ones are flagged for a person to approve.
"""
import csv
import json
from collections import Counter
from pathlib import Path

from .drafter import draft_reply
from .models import Decision, Email
from .policy import needs_human
from .triage import triage


class EmailAgent:
    def __init__(self, llm=None, signature: str = "Customer Team", company_info: str = ""):
        self.llm = llm
        self.signature = signature
        self.company_info = company_info

    def process(self, email: Email) -> Decision:
        t = triage(email, self.llm)
        human, reason = needs_human(t, email.body)
        draft = draft_reply(email, t, self.llm, self.signature, self.company_info)
        if t.category == "spam":
            human, reason = False, "spam: no reply"
        return Decision(email, t, draft, human, reason)

    def run(self, emails: list[Email], out_dir: str | Path) -> list[Decision]:
        out = Path(out_dir)
        (out / "drafts").mkdir(parents=True, exist_ok=True)
        decisions = [self.process(e) for e in emails]
        self._write_drafts(decisions, out / "drafts")
        self._write_leads(decisions, out / "leads.csv")
        self._write_report(decisions, out / "report.json")
        return decisions

    @staticmethod
    def _write_drafts(decisions: list[Decision], folder: Path) -> None:
        for d in decisions:
            if not d.draft:
                continue
            status = "NEEDS APPROVAL" if d.needs_human else "ready for review"
            (folder / f"{d.email.id}.md").write_text(
                f"To: {d.email.sender}\nSubject: Re: {d.email.subject}\n"
                f"Status: {status} ({d.reason})\nCategory: {d.triage.category} | Urgency: {d.triage.urgency}\n"
                f"---\n{d.draft}\n",
                encoding="utf-8",
            )

    @staticmethod
    def _write_leads(decisions: list[Decision], path: Path) -> None:
        with path.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig opens cleanly in Excel
            writer = csv.writer(f)
            writer.writerow(["email_id", "name", "company", "phone", "interest", "sender", "urgency"])
            for d in decisions:
                if d.triage.category == "sales_lead":
                    lead = d.triage.lead
                    writer.writerow([d.email.id, lead.name, lead.company, lead.phone, lead.interest,
                                     d.email.sender, d.triage.urgency])

    @staticmethod
    def _write_report(decisions: list[Decision], path: Path) -> None:
        report = {
            "total": len(decisions),
            "by_category": dict(Counter(d.triage.category for d in decisions)),
            "needs_approval": [
                {"id": d.email.id, "subject": d.email.subject, "reason": d.reason}
                for d in decisions if d.needs_human
            ],
            "leads": sum(d.triage.category == "sales_lead" for d in decisions),
        }
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
