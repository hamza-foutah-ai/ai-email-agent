"""Understand an email: category, urgency, language, summary and lead details."""
import re

from .llm import extract_json
from .models import CATEGORIES, Email, Lead, Triage

TRIAGE_PROMPT = f"""You triage incoming business emails for a company in the GCC.
Return ONLY a JSON object with these keys:
- category: one of {list(CATEGORIES)}
- urgency: "low", "medium" or "high"
- language: "ar" or "en" (the language the customer wrote in)
- summary: one short line in English for the internal team
- lead: {{"name": "", "company": "", "phone": "", "interest": ""}} (fill what the email states, else "")
- confidence: number from 0 to 1
Do not invent facts that are not in the email."""

_KEYWORDS = {
    "complaint": ["complaint", "disappointed", "unacceptable", "refund", "terrible", "شكوى", "سيء", "غير مقبول", "استرجاع", "استرداد", "زعلان"],
    "sales_lead": ["quote", "price", "pricing", "interested", "demo", "proposal", "عرض سعر", "سعر", "اسعار", "مهتم", "عرض", "نرغب", "تجربة"],
    "invoice": ["invoice", "payment", "receipt", "فاتورة", "دفع", "سداد", "ايصال"],
    "support": ["not working", "error", "problem", "help", "issue", "login", "مشكلة", "لا يعمل", "خطأ", "مساعدة", "تسجيل الدخول"],
    "spam": ["lottery", "winner", "crypto", "click here", "you won", "ربحت", "جائزة"],
}
_URGENT = ["urgent", "asap", "immediately", "today", "عاجل", "فورا", "فوراً", "اليوم", "ضروري"]
_PHONE = re.compile(r"(\+?\d[\d\s-]{7,}\d)")


def _is_arabic(text: str) -> bool:
    return sum("؀" <= c <= "ۿ" for c in text) > sum(c.isascii() and c.isalpha() for c in text)


def rule_based_triage(email: Email) -> Triage:
    """Offline fallback: keyword rules in Arabic and English."""
    text = f"{email.subject} {email.body}".lower()
    category, hits = "other", 0
    for cat in ("spam", "complaint", "invoice", "support", "sales_lead"):  # priority order
        n = sum(k in text for k in _KEYWORDS[cat])
        if n > hits:
            category, hits = cat, n
    urgency = "high" if any(k in text for k in _URGENT) or category == "complaint" else "medium"
    if category in ("spam", "other"):
        urgency = "low"
    phone = _PHONE.search(email.body)
    lead = Lead(name=email.sender.split("<")[0].strip(), phone=phone.group(1).strip() if phone else "",
                interest=email.subject) if category == "sales_lead" else Lead()
    return Triage(category, urgency, "ar" if _is_arabic(text) else "en",
                  summary=email.subject[:80], lead=lead,
                  confidence=0.9 if hits >= 2 else 0.6 if hits == 1 else 0.3).validate()


def llm_triage(email: Email, llm) -> Triage:
    raw = llm.complete(TRIAGE_PROMPT, f"From: {email.sender}\nSubject: {email.subject}\n\n{email.body}")
    data = extract_json(raw)
    lead = Lead(**{k: str(v) for k, v in (data.get("lead") or {}).items() if k in Lead.__dataclass_fields__})
    return Triage(
        category=data.get("category", "other"),
        urgency=data.get("urgency", "medium"),
        language=data.get("language", "en"),
        summary=data.get("summary", email.subject),
        lead=lead,
        confidence=data.get("confidence", 0.5),
    ).validate()


def triage(email: Email, llm=None) -> Triage:
    """Use Claude when available; fall back to rules if there is no LLM or its output is broken."""
    if llm is None:
        return rule_based_triage(email)
    try:
        return llm_triage(email, llm)
    except (ValueError, KeyError, TypeError):
        result = rule_based_triage(email)
        result.confidence = min(result.confidence, 0.5)  # forces human review
        return result
