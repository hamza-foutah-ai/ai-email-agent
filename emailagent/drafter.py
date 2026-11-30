"""Draft a reply in the customer's language."""
from .models import Email, Triage

DRAFT_PROMPT = """You write short, polite email replies for a company's customer team.
Rules: reply in {language}; 3 to 6 sentences; never promise refunds, prices, dates or
anything not stated in the email or company info; end with the signature "{signature}".
Company info: {company_info}"""

TEMPLATES = {
    ("sales_lead", "en"): "Hello {name},\n\nThank you for your interest in {interest}. A member of our sales team will contact you within one working day with the details you asked for.\n\nBest regards,\n{signature}",
    ("sales_lead", "ar"): "مرحباً {name}،\n\nشكراً لتواصلك معنا بخصوص: {interest}. سيتواصل معك أحد أعضاء فريق المبيعات خلال يوم عمل واحد بالتفاصيل المطلوبة.\n\nمع أطيب التحيات،\n{signature}",
    ("support", "en"): "Hello,\n\nThank you for reaching out. We have received your request about \"{subject}\" and our support team is looking into it. We will update you shortly.\n\nBest regards,\n{signature}",
    ("support", "ar"): "مرحباً،\n\nشكراً لتواصلك معنا. استلمنا طلبك بخصوص \"{subject}\" وفريق الدعم يعمل عليه، وسنعود إليك قريباً.\n\nمع أطيب التحيات،\n{signature}",
    ("complaint", "en"): "Hello,\n\nWe are sorry for your experience. Your message has been escalated to a manager, who will contact you personally.\n\nBest regards,\n{signature}",
    ("complaint", "ar"): "مرحباً،\n\nنعتذر عن تجربتك. تم رفع رسالتك إلى أحد المدراء وسيتواصل معك شخصياً.\n\nمع أطيب التحيات،\n{signature}",
    ("invoice", "en"): "Hello,\n\nThank you. Your message about \"{subject}\" was forwarded to our accounts team, who will get back to you.\n\nBest regards,\n{signature}",
    ("invoice", "ar"): "مرحباً،\n\nشكراً لك. تم تحويل رسالتك بخصوص \"{subject}\" إلى قسم الحسابات وسيتواصلون معك.\n\nمع أطيب التحيات،\n{signature}",
    ("other", "en"): "Hello,\n\nThank you for your email. The right person on our team will reply soon.\n\nBest regards,\n{signature}",
    ("other", "ar"): "مرحباً،\n\nشكراً لرسالتك. سيقوم الشخص المختص في فريقنا بالرد عليك قريباً.\n\nمع أطيب التحيات،\n{signature}",
}


def draft_reply(email: Email, triage: Triage, llm=None, signature: str = "Customer Team",
                company_info: str = "") -> str:
    if triage.category == "spam":
        return ""
    if llm is not None:
        system = DRAFT_PROMPT.format(language="Arabic" if triage.language == "ar" else "English",
                                     signature=signature, company_info=company_info or "not provided")
        return llm.complete(system, f"Subject: {email.subject}\n\n{email.body}").strip()
    template = TEMPLATES.get((triage.category, triage.language), TEMPLATES[("other", triage.language)])
    name = triage.lead.name or ("عميلنا العزيز" if triage.language == "ar" else "there")
    interest = triage.lead.interest or email.subject
    return template.format(name=name, interest=interest, subject=email.subject, signature=signature)
