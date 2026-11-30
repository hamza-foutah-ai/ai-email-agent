from dataclasses import asdict, dataclass, field

CATEGORIES = ("sales_lead", "support", "complaint", "invoice", "spam", "other")
URGENCY = ("low", "medium", "high")


@dataclass
class Email:
    id: str
    sender: str
    subject: str
    body: str
    received: str = ""


@dataclass
class Lead:
    name: str = ""
    company: str = ""
    phone: str = ""
    interest: str = ""


@dataclass
class Triage:
    category: str
    urgency: str
    language: str          # "ar" or "en"
    summary: str           # one line, for the team
    lead: Lead = field(default_factory=Lead)
    confidence: float = 1.0

    def validate(self) -> "Triage":
        """Make LLM output safe to use: unknown values fall back to safe defaults."""
        if self.category not in CATEGORIES:
            self.category, self.confidence = "other", min(self.confidence, 0.5)
        if self.urgency not in URGENCY:
            self.urgency = "medium"
        if self.language not in ("ar", "en"):
            self.language = "en"
        self.confidence = max(0.0, min(1.0, float(self.confidence)))
        return self

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Decision:
    email: Email
    triage: Triage
    draft: str            # empty for spam
    needs_human: bool     # True = goes to the approval queue, never auto-sent
    reason: str           # why it needs a human (or "auto-ready")
