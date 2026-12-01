# AI Email Agent

An agent that reads a company inbox, **understands each email (Arabic or English), captures sales leads, and drafts replies**, while sending anything sensitive to a person for approval. It never sends email on its own.

Built for small and mid-size companies in the GCC whose teams lose hours every day sorting email by hand and answer leads too late.

**Demo video (1 min):** [watch the agent triage an inbox, capture leads and draft replies](docs/ai-email-agent-demo.mp4)

## What it does

For every incoming email:

1. **Triage** – category (`sales_lead`, `support`, `complaint`, `invoice`, `spam`, `other`), urgency, language and a one-line summary
2. **Lead capture** – name, company, phone and interest go into `leads.csv` (opens in Excel)
3. **Draft reply** – in the customer's own language, written by Claude or from templates
4. **Human-in-the-loop** – complaints, refunds, legal or contract words, high urgency and low-confidence cases are flagged **NEEDS APPROVAL**
5. **Report** – counts by category and the approval queue in `report.json`

```
inbox ──► triage (Claude → JSON) ──► policy rules ──► draft reply ──► drafts/ + leads.csv + report.json
              │ broken output?                                            (a person approves and sends)
              └──► rule-based fallback + forced human review
```

## Sample run

```
$ python run.py
Mode: demo (rules + templates) | emails: 6

✓ ready     sales_lead medium ar  طلب عرض سعر لنظام شات بوت
✓ ready     sales_lead medium en  Pricing for AI training for 40 employees
⚠ APPROVAL  complaint  high   ar  شكوى بخصوص التأخير
⚠ APPROVAL  support    high   en  Chatbot not working since this morning
✓ ready     invoice    medium ar  فاتورة شهر نوفمبر
✓ ready     spam       low    en  You won $1,000,000!!!
```

## Run it

```bash
pip install -r requirements.txt

python run.py                               # sample inbox, demo mode (no API key)

export ANTHROPIC_API_KEY=sk-ant-...
python run.py                               # Claude triage + drafting

export IMAP_PASSWORD=app-password
python run.py --imap imap.gmail.com --user you@company.com   # real mailbox, read-only
```

## Design choices

| Choice | Why |
|---|---|
| Claude returns **strict JSON**, validated in `models.py` | Unknown categories or bad values fall back to safe defaults |
| **Rule-based fallback** (`triage.py`) | Keeps working if the API is down or the output is broken; confidence is lowered so a person reviews it |
| **Never auto-send** | Drafts land in `output/drafts/`; sensitive ones are marked for approval |
| IMAP opened **read-only** | The agent cannot delete or change emails |
| `utf-8-sig` CSV | Arabic shows correctly when the file is opened in Excel |

## Project structure

```
emailagent/
  models.py   Email, Triage, Lead, Decision + validation
  triage.py   Claude JSON triage + Arabic/English keyword fallback
  policy.py   human-approval rules
  drafter.py  Claude drafting + bilingual templates
  inbox.py    JSON inbox, raw email parsing, IMAP (read-only)
  agent.py    orchestration and output files
run.py        command line
tests/        9 tests (pytest -q)
```

## Next steps

- Gmail / Outlook API with one-click approve-and-send
- Push leads straight into a CRM (HubSpot, Zoho, Salesforce)
- WhatsApp alert to the sales manager for hot leads

## Author

**Hamza Foutah** — AI & Digital Transformation Specialist · [LinkedIn](https://www.linkedin.com/in/hamza-foutah)
