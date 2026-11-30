"""Run the email agent.

    python run.py                          # sample inbox in data/inbox, demo mode
    ANTHROPIC_API_KEY=... python run.py    # Claude does triage and drafting
    python run.py --imap imap.gmail.com --user you@gmail.com   # real mailbox (password from IMAP_PASSWORD)
"""
import argparse
import os

from emailagent import EmailAgent, fetch_imap, load_json_inbox
from emailagent.llm import get_llm


def main() -> None:
    p = argparse.ArgumentParser(description="AI email agent")
    p.add_argument("--inbox", default="data/inbox")
    p.add_argument("--out", default="output")
    p.add_argument("--imap")
    p.add_argument("--user")
    p.add_argument("--signature", default="Customer Team")
    args = p.parse_args()

    emails = (fetch_imap(args.imap, args.user, os.environ["IMAP_PASSWORD"]) if args.imap
              else load_json_inbox(args.inbox))
    llm = get_llm()
    print(f"Mode: {'Claude' if llm else 'demo (rules + templates)'} | emails: {len(emails)}\n")

    decisions = EmailAgent(llm, signature=args.signature).run(emails, args.out)
    for d in decisions:
        flag = "⚠ APPROVAL" if d.needs_human else "✓ ready"
        print(f"{flag:11} {d.triage.category:10} {d.triage.urgency:6} {d.triage.language}  {d.email.subject[:50]}")
    print(f"\nDrafts: {args.out}/drafts/  |  Leads: {args.out}/leads.csv  |  Report: {args.out}/report.json")


if __name__ == "__main__":
    main()
