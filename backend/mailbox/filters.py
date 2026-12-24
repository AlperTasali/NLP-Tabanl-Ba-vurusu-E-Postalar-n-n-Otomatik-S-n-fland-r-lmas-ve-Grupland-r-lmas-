"""IMAP posta filtresi: profillere ve Atölye şablonlarına göre alakalı mail seçer."""

import re

from applications.classifier_student import STUDENT_RULES
from applications.models import WorkspaceCategory, WorkspaceSettings

# ---------------------------------------------------------------- HR başvuru filtresi (v2)
# Kural (herhangi biri yeterli): a) belge eki (PDF/TXT/DOC…) b) konuda güçlü
# başvuru ifadesi c) gövdenin ilk 800 karakterinde başvuru niyeti.
# Bülten/bildirim gönderenleri (no-reply, newsletter, notifications…) b/c'yi
# geçemez; belge eki varsa her zaman geçer.
SUBJECT_KEYWORDS = (
    "başvuru",
    "basvuru",
    "özgeçmiş",
    "ozgecmis",
    "resume",
    "application",
    "applied",
    "cv",
)

BODY_INTENT_PHRASES = (
    "başvuruyorum",
    "başvurmak istiyorum",
    "başvurum",
    "başvuruda bulunuyorum",
    "özgeçmiş",
    "ozgecmis",
    "cv'm",
    "ekteki cv",
    "adayım",
    "i am applying",
    "i'm applying",
    "applying for",
    "apply for the",
    "my resume",
    "application for",
)

SENDER_DENY_SUBSTRINGS = (
    "no-reply",
    "noreply",
    "donotreply",
    "do-not-reply",
    "newsletter",
    "notification",
    "mailer-daemon",
    "postmaster",
)

_BODY_CV_PATTERN = re.compile(r"\bcv(?:['’][a-zçğıöşü]+)?\b")
_BODY_PORTFOLIO_TERMS = ("özgeçmiş", "ozgecmis", "resume", "portfolyo", "portfolio")

_DOCUMENT_CONTENT_TYPES = {
    "application/pdf",
    "text/plain",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.oasis.opendocument.text",
    "application/rtf",
}
_DOCUMENT_EXTENSIONS = (".pdf", ".txt", ".doc", ".docx", ".odt", ".rtf")

# Öğrenci profilinde gürültü kategorisinin anahtar kelimeleri tek başına
# kabul sebebi değildir; üniversite/akademik sinyaller ve diğer şeritler aranır.
_STUDENT_EXTRA_KEYWORDS = (
    "öğrenci",
    "ogrenci",
    "hoca",
    "ders",
    "kampüs",
    "kampus",
    "fakülte",
    "fakulte",
    "bölüm",
    "bolum",
    "üniversite",
    "universite",
    "akademik",
    "takvim",
)
_ACADEMIC_DOMAIN_SUFFIXES = (".edu.tr", ".edu", ".ac.tr", ".edu.az")
_STOP_WORDS = {
    "ve", "veya", "ile", "için", "icin", "olan", "olarak", "bir", "bu", "şu", "su",
    "the", "and", "for", "with", "from", "this", "that", "your", "you", "our",
}


def _filter_normalize(text: str) -> str:
    return (text or "").replace("İ", "i").replace("I", "ı").lower()


def _has_document_attachment(parsed) -> bool:
    for item in parsed.attachments or []:
        filename = _filter_normalize(item.get("filename", ""))
        if item.get("content_type") in _DOCUMENT_CONTENT_TYPES or filename.endswith(
            _DOCUMENT_EXTENSIONS
        ):
            return True
    return False


def _looks_like_job_application(parsed) -> bool:
    """HR ön elemesi: yanlış negatif (kaçan başvuru) kabul edilmez."""
    if _has_document_attachment(parsed):
        return True

    sender = _filter_normalize(parsed.sender_email)
    if any(pattern in sender for pattern in SENDER_DENY_SUBSTRINGS):
        return False

    subject = _filter_normalize(parsed.subject)
    if any(keyword in subject for keyword in SUBJECT_KEYWORDS):
        return True

    body_head = _filter_normalize((parsed.clean_text or parsed.body_text or "")[:800])
    if any(phrase in body_head for phrase in BODY_INTENT_PHRASES):
        return True
    if _BODY_CV_PATTERN.search(body_head):
        return True
    return any(term in body_head for term in _BODY_PORTFOLIO_TERMS)


def _message_text(parsed) -> str:
    return _filter_normalize(
        " ".join(
            part
            for part in (
                parsed.subject,
                parsed.clean_text,
                parsed.body_text,
                getattr(parsed, "attachment_text", ""),
            )
            if part
        )
    )


def _looks_like_student_mail(parsed) -> bool:
    """Öğrenci profili: akademik/üniversite maili kabul, ilgisiz kutu dışı."""
    text = _message_text(parsed)
    for code, keywords in STUDENT_RULES.items():
        if code == "NOISE_PROMO":
            continue
        if any(_filter_normalize(keyword) in text for keyword in keywords):
            return True
    if any(_filter_normalize(keyword) in text for keyword in _STUDENT_EXTRA_KEYWORDS):
        return True
    sender = _filter_normalize(parsed.sender_email)
    domain = sender.rsplit("@", 1)[1] if "@" in sender else ""
    if domain.endswith(_ACADEMIC_DOMAIN_SUFFIXES):
        # Üniversite alanından gelen toplu bültenler, akademik sinyal yoksa elenir.
        return not any(pattern in sender for pattern in SENDER_DENY_SUBSTRINGS)
    return False


def _tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9çğıöşü]+", _filter_normalize(text))
    return [word for word in words if len(word) >= 4 and word not in _STOP_WORDS]


def _custom_relevance_terms(category) -> tuple[list[str], list[str]]:
    """Kategori için (metin terimleri, gönderen kalıpları) üretir."""
    sender_patterns = [
        _filter_normalize(str(pattern)).strip()
        for pattern in (category.sender_patterns or [])
        if str(pattern).strip()
    ]
    keywords = [
        _filter_normalize(str(keyword)).strip()
        for keyword in (category.keywords or [])
        if str(keyword).strip()
    ]
    if not keywords:
        keywords = _tokens(category.label) + _tokens(category.description or "")
    return keywords, sender_patterns


class MessageFilter:
    """Her mesaj için ``evaluate(parsed) -> (skip, reason)`` çalıştırır."""

    def __init__(self, evaluator):
        self._evaluator = evaluator

    def evaluate(self, parsed) -> tuple[bool, str]:
        return self._evaluator(parsed)

    def __call__(self, parsed) -> bool:
        skip, _reason = self.evaluate(parsed)
        return skip


def build_message_filter(company) -> MessageFilter:
    """Şirket/profil için bir ``MessageFilter`` döndürür.

    Filtre bir senkron turunda bir kez kurulur; şerit/ayar sorguları her mail
    için tekrarlanmaz. HR başvuru ön elemesi, öğrenci akademik ilgi filtresi
    ve custom şablonların şerit/kural eşleşmesi burada yönetilir.
    """
    profile = getattr(company, "workspace_profile", "hr")
    if profile == "student":
        def evaluate_student(parsed):
            if _looks_like_student_mail(parsed):
                return False, ""
            sender = _filter_normalize(parsed.sender_email)
            if any(pattern in sender for pattern in SENDER_DENY_SUBSTRINGS):
                return True, "Bülten/bildirim göndereni"
            domain = sender.rsplit("@", 1)[1] if "@" in sender else ""
            if domain.endswith(_ACADEMIC_DOMAIN_SUFFIXES):
                return True, "Üniversite alanından akademik olmayan toplu mail"
            return True, "Akademik/üniversite sinyali yok"

        return MessageFilter(evaluate_student)

    if profile != "custom":
        def evaluate_hr(parsed):
            if _looks_like_job_application(parsed):
                return False, ""
            sender = _filter_normalize(parsed.sender_email)
            if any(pattern in sender for pattern in SENDER_DENY_SUBSTRINGS):
                return True, "Bülten/bildirim göndereni"
            return True, "Başvuru niyeti, CV eki veya konu anahtarı yok"

        return MessageFilter(evaluate_hr)

    settings_obj = WorkspaceSettings.objects.filter(company=company).first()
    blocked_patterns = [
        _filter_normalize(str(pattern)).strip()
        for pattern in (getattr(settings_obj, "blocked_patterns", None) or [])
        if str(pattern).strip()
    ]
    allowed_domains = []
    for domain in getattr(settings_obj, "allowed_domains", None) or []:
        value = _filter_normalize(str(domain)).strip().lstrip("@")
        if value:
            allowed_domains.append(value)
    require_attachment = bool(getattr(settings_obj, "require_attachment", False))

    categories = list(
        WorkspaceCategory.objects.filter(company=company, is_active=True).only(
            "label",
            "description",
            "keywords",
            "sender_patterns",
        )
    )
    category_rules = [_custom_relevance_terms(category) for category in categories]

    def evaluate_custom(parsed):
        sender = _filter_normalize(parsed.sender_email)
        subject = _filter_normalize(parsed.subject)
        for pattern in blocked_patterns:
            if pattern in sender or pattern in subject:
                return True, f"Engellenen kalıp: {pattern}"
        if allowed_domains:
            sender_domain = sender.rsplit("@", 1)[1] if "@" in sender else ""
            if not any(
                sender_domain == domain or sender_domain.endswith("." + domain)
                for domain in allowed_domains
            ):
                return True, f"İzin verilmeyen alan adı: {sender_domain or '-'}"
        if require_attachment and not parsed.attachments:
            return True, "Ek zorunlu"

        if category_rules:
            text = _message_text(parsed)
            for keywords, sender_patterns in category_rules:
                if any(pattern in sender for pattern in sender_patterns):
                    return False, ""
                if any(keyword in text for keyword in keywords):
                    return False, ""
            return True, "Hiçbir şerit/kural eşleşmedi"

        # Şerit tanımlanmamış custom alanda açık ayar varsa yalnız ayarları uygula;
        # hiçbir kural yoksa okunmamış tüm kutuyu Kanban'a dökmemek için atla.
        if blocked_patterns or allowed_domains or require_attachment:
            return False, ""
        return True, "Özel alanda şerit/kural tanımlı değil"

    return MessageFilter(evaluate_custom)


def _should_skip_message(company, parsed) -> bool:
    """Tek mesaj için filtreyi çalıştırır (testler ve tekil kontroller için)."""
    return build_message_filter(company)(parsed)
