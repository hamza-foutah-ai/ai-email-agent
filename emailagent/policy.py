"""Human-in-the-loop rules. The agent drafts; people approve anything sensitive."""
from .models import Triage

SENSITIVE_WORDS = ["refund", "legal", "lawyer", "court", "contract", "cancel", "استرداد", "محامي", "قانوني", "عقد", "الغاء", "إلغاء"]


def needs_human(triage: Triage, body: str, min_confidence: float = 0.7) -> tuple[bool, str]:
    text = body.lower()
    if triage.category == "complaint":
        return True, "complaint: a person should reply"
    if any(w in text for w in SENSITIVE_WORDS):
        return True, "mentions refund, legal or contract terms"
    if triage.urgency == "high":
        return True, "high urgency"
    if triage.confidence < min_confidence:
        return True, f"low confidence ({triage.confidence:.2f})"
    return False, "auto-ready"
