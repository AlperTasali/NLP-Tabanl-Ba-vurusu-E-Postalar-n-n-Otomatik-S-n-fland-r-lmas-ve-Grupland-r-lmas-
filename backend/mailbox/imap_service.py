"""IMAP bağlantısı, e-posta çekme, MIME ayrıştırma ve temel temizleme."""
import hashlib
import imaplib
import logging
import os
import re
import socket
import ssl
import time
from dataclasses import dataclass
from datetime import datetime, timezone as dt_timezone
from email import message_from_bytes, policy
from email.utils import parseaddr, parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
from typing import Optional

from django.core.files.base import ContentFile
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Max

from applications.classifier import adapter_label, classify
from applications.extraction import extract_structured
from applications.models import (
    ApplicationAttachment,
    EmailApplication,
    PredictionHistory,
    ProcessingEvent,
)
from applications.statuses import default_status_key
from companies.models import Company

from .models import ImapCursor
from .security import (
    InvalidImapHost,
    InvalidMailboxName,
    resolve_imap_host,
    validate_mailbox_name,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------- Hatalar
class ImapServiceError(Exception):
    """Servis katmanının temel hatası."""


class ImapAuthenticationError(ImapServiceError):
    """Kullanıcı adı/şifre reddedildi."""


class ImapConnectionError(ImapServiceError):
    """Sunucuya ulaşılamadı veya bağlantı koptu."""


# ---------------------------------------------------------------- Ayarlar
@dataclass
class ImapConfig:
    host: str
    username: str
    password: str
    port: int = 993
    mailbox: str = "INBOX"
    timeout: int = 30
    use_ssl: bool = True


@dataclass
class ParsedEmail:
    uid: int
    message_id: str
    sender_name: str
    sender_email: str
    subject: str
    sent_at: Optional[datetime]
    body_text: str
    body_html: str
    clean_text: str
    attachment_text: str = ""
    # [{filename, content_type, data}] — orijinal dosya baytları saklanır (G3)
    attachments: list = None
    # (filename, bytes, content_type) — PDF içindeki en olası aday fotoğrafı
    photo: tuple = None

    def __post_init__(self):
        if self.attachments is None:
            self.attachments = []


# ---------------------------------------------------------------- Bağlantı
def connect(config: ImapConfig, retries: int = 3) -> imaplib.IMAP4:
    """Bağlantıyı üstel geri çekilmeyle (retry/backoff) kurar.

    Kimlik doğrulama hataları retry edilmez; bağlantı hataları
    en fazla ``retries`` kez denenir.
    """
    last_exc = None
    for attempt in range(retries):
        try:
            return _connect_once(config)
        except ImapAuthenticationError:
            raise
        except ImapConnectionError as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(0.5 * (2 ** attempt))
    raise last_exc


def _connect_pinned(addresses: list[str], port: int, timeout):
    """Doğrulanmış IP'lerden birine doğrudan TCP bağlantısı açar (DNS yok)."""
    last_exc = None
    for address in addresses:
        try:
            return socket.create_connection((address, port), timeout)
        except OSError as exc:
            last_exc = exc
    if last_exc is not None:
        raise last_exc
    raise OSError("Bağlanılacak adres bulunamadı.")


class _PinnedIMAP4(imaplib.IMAP4):
    """Hostname çözümü yapmadan, önceden doğrulanmış IP'ye bağlanan IMAP4."""

    def __init__(self, host, port, timeout, addresses):
        self._addresses = tuple(addresses)
        super().__init__(host, port, timeout=timeout)

    def _create_socket(self, timeout):
        return _connect_pinned(self._addresses, self.port, timeout)


class _PinnedIMAP4_SSL(imaplib.IMAP4_SSL):
    """PINLENMİŞ IP'ye bağlanıp TLS'i orijinal hostname ile doğrulayan IMAP4_SSL."""

    def __init__(self, host, port, ssl_context, timeout, addresses):
        self._addresses = tuple(addresses)
        super().__init__(host, port, ssl_context=ssl_context, timeout=timeout)

    def _create_socket(self, timeout):
        sock = _connect_pinned(self._addresses, self.port, timeout)
        try:
            return self.ssl_context.wrap_socket(sock, server_hostname=self.host)
        except Exception:
            try:
                sock.close()
            except OSError:
                pass
            raise


def _connect_once(config: ImapConfig) -> imaplib.IMAP4:
    """Tek denemede IMAP bağlantısı kurar ve oturum açar.

    Host bir kez doğrulanıp IP'leri pinlenir; bağlantı aynı IP'lere yapılır.
    """
    try:
        host, addresses = resolve_imap_host(config.host)
    except InvalidImapHost as exc:
        raise ImapConnectionError(str(exc)) from exc
    try:
        if config.use_ssl:
            context = ssl.create_default_context()  # sertifika + hostname doğrulaması açık
            conn = _PinnedIMAP4_SSL(
                host,
                config.port,
                ssl_context=context,
                timeout=config.timeout,
                addresses=addresses,
            )
        else:
            conn = _PinnedIMAP4(
                host, config.port, config.timeout, addresses
            )
    except ssl.SSLError as exc:
        raise ImapConnectionError(f"TLS hatası: {exc}") from exc
    except (socket.gaierror, socket.timeout, TimeoutError, ConnectionError, OSError) as exc:
        raise ImapConnectionError(f"Sunucuya bağlanılamadı: {exc}") from exc

    try:
        conn.login(config.username, config.password)
    except imaplib.IMAP4.error as exc:
        _safe_logout(conn)
        raise ImapAuthenticationError("IMAP kimlik doğrulaması başarısız.") from exc
    except (socket.timeout, TimeoutError, ConnectionError, OSError) as exc:
        _safe_logout(conn)
        raise ImapConnectionError(f"Giriş sırasında bağlantı hatası: {exc}") from exc
    return conn


def _safe_logout(conn: imaplib.IMAP4_SSL) -> None:
    try:
        conn.logout()
    except Exception:  # bağlantı zaten kopmuş olabilir
        pass


def _select_mailbox(conn: imaplib.IMAP4_SSL, mailbox: str) -> int:
    """Posta kutusunu salt-okunur açar ve UIDVALIDITY değerini döndürür."""
    try:
        safe_mailbox = validate_mailbox_name(mailbox)
    except InvalidMailboxName as exc:
        raise ImapServiceError(str(exc)) from exc
    typ, _ = conn.select(f'"{safe_mailbox}"', readonly=True)
    if typ != "OK":
        raise ImapServiceError(f"Posta kutusu açılamadı: {safe_mailbox}")
    typ, data = conn.response("UIDVALIDITY")
    try:
        return int(data[0])
    except (TypeError, ValueError, IndexError) as exc:
        raise ImapServiceError("UIDVALIDITY okunamadı.") from exc


# ---------------------------------------------------------------- Temizleme
_BLOCK_TAGS = {
    "p", "div", "br", "tr", "li", "ul", "ol", "table", "h1", "h2", "h3",
    "h4", "h5", "h6", "blockquote", "section", "article", "hr",
}
_SKIP_TAGS = {"script", "style", "head", "title"}


class _HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._parts = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
        elif tag in _BLOCK_TAGS:
            self._parts.append("\n")

    def handle_endtag(self, tag):
        if tag in _SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag in _BLOCK_TAGS:
            self._parts.append("\n")

    def handle_data(self, data):
        if self._skip_depth == 0:
            self._parts.append(data)

    def get_text(self) -> str:
        return "".join(self._parts)


def strip_html(html: str) -> str:
    parser = _HTMLTextExtractor()
    try:
        parser.feed(html)
        parser.close()
    except Exception:  # bozuk HTML: etiketleri regex ile at
        return re.sub(r"<[^>]+>", " ", html)
    return parser.get_text()


def clean_text(text: str) -> str:
    """HTML etiketlerini, fazla boşluk ve satırları temizler."""
    if not text:
        return ""
    text = text.replace("\x00", "")  # PostgreSQL NUL karakterini kabul etmez
    if re.search(r"<\s*(html|body|div|p|br|table|span|a)\b", text, re.I):
        text = strip_html(text)
    text = unescape(text)
    text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)  # sıfır genişlikli karakterler
    text = text.replace("\xa0", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ---------------------------------------------------------------- MIME ayrıştırma
def _decode_part(part) -> str:
    try:
        content = part.get_content()
    except (LookupError, UnicodeDecodeError, AssertionError):
        payload = part.get_payload(decode=True) or b""
        charset = part.get_content_charset() or "utf-8"
        try:
            content = payload.decode(charset, errors="replace")
        except LookupError:
            content = payload.decode("utf-8", errors="replace")
    return str(content).replace("\x00", "")


def _extract_bodies(msg) -> tuple:
    """multipart/tekil mesajlardan (düz metin, html) gövdelerini güvenle çıkarır."""
    text, html = "", ""
    for part in msg.walk():
        if part.is_multipart():
            continue
        if part.get_content_disposition() == "attachment":
            continue
        ctype = part.get_content_type()
        if ctype == "text/plain" and not text:
            text = _decode_part(part)
        elif ctype == "text/html" and not html:
            html = _decode_part(part)
    return text, html


def extract_pdf_text(data: bytes) -> str:
    """PDF ekinden metin çıkarır; başarısızsa boş döner (akış asla kırılmaz)."""
    try:
        from io import BytesIO

        from pypdf import PdfReader

        reader = PdfReader(BytesIO(data))
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(pages).strip()
    except Exception:
        logger.warning("PDF metni çıkarılamadı", exc_info=True)
        return ""


MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024


def _extract_attachments(msg):
    """PDF ve düz metin eklerinden metin + orijinal baytları çıkarır.

    Döner: (birleşik_metin, attachment_listesi)
    - metin toplamı 20000 karakterle sınırlanır
    - 5 MB üstü ekler saklanmaz (yalnızca metin çıkarımı atlanır)
    """
    sections = []
    items = []
    total = 0
    for part in msg.walk():
        if part.is_multipart():
            continue
        filename = part.get_filename()
        if not filename:
            continue
        content_type = part.get_content_type()
        payload = part.get_payload(decode=True) or b""
        if len(payload) > MAX_ATTACHMENT_BYTES:
            logger.warning("Ek cok buyuk, atlandi: %s (%s bayt)", filename, len(payload))
            continue
        items.append(
            {"filename": filename, "content_type": content_type, "data": payload}
        )
        text = ""
        if content_type == "application/pdf":
            text = extract_pdf_text(payload)
        elif content_type.startswith("text/"):
            charset = part.get_content_charset() or "utf-8"
            try:
                text = payload.decode(charset, errors="replace")
            except LookupError:
                text = payload.decode("utf-8", errors="replace")
        if text.strip():
            sections.append(f"[{filename}]\n{text.strip()}")
            total += len(text)
            if total >= 20000:
                break
    joined = "\n\n".join(sections)
    return joined[:20000], items


def _extract_photo(data: bytes):
    """PDF içindeki en büyük görüntüyü (aday fotoğrafı adayı) çıkarır.

    Döner: (filename, bytes, content_type) veya None. Azami 2 MB.
    """
    try:
        from io import BytesIO

        from pypdf import PdfReader

        reader = PdfReader(BytesIO(data))
        best = None
        for page in reader.pages:
            for image in page.images:
                payload = image.data or b""
                if not payload or len(payload) > 2 * 1024 * 1024:
                    continue
                name = (image.name or "foto.jpg").split("/")[-1]
                lower = name.lower()
                # Uzantı belirsizse sihirli baytlardan türü çıkar
                if payload[:2] == b"\xff\xd8":
                    content_type = "image/jpeg"
                    if not lower.endswith((".jpg", ".jpeg")):
                        name += ".jpg"
                elif payload[:8] == b"\x89PNG\r\n\x1a\n":
                    content_type = "image/png"
                    if not lower.endswith(".png"):
                        name += ".png"
                elif lower.endswith((".jpg", ".jpeg")):
                    content_type = "image/jpeg"
                elif lower.endswith(".png"):
                    content_type = "image/png"
                elif lower.endswith(".gif"):
                    content_type = "image/gif"
                else:
                    continue
                if best is None or len(payload) > len(best[1]):
                    best = (name, payload, content_type)
        return best
    except Exception:
        logger.warning("PDF gorseli cikarilamadi", exc_info=True)
        return None


def save_photo_attachment(application, photo):
    """Çıkarılan fotoğrafı ApplicationAttachment olarak kaydeder."""
    if not photo:
        return None
    from applications.models import ApplicationAttachment

    filename, data, content_type = photo
    safe_name = os.path.basename(filename)[:255] or "foto.jpg"
    row = ApplicationAttachment(
        application=application,
        filename=safe_name,
        content_type=content_type,
        size=len(data),
    )
    row.file.save(safe_name, ContentFile(data), save=False)
    try:
        row.save()
    except Exception:
        try:
            if row.file:
                row.file.delete(save=False)
        except Exception:
            logger.warning("Sahipsiz fotoğraf temizlenemedi", exc_info=True)
        raise
    return row


def _parse_date(value) -> Optional[datetime]:
    if not value:
        return None
    try:
        dt = parsedate_to_datetime(str(value))
    except (TypeError, ValueError, IndexError):
        return None
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=dt_timezone.utc)
    return dt


def _normalize_message_id(raw_message: bytes, header_value) -> str:
    message_id = str(header_value or "").strip()
    if not message_id:
        digest = hashlib.sha256(raw_message).hexdigest()
        return f"<generated-{digest}@local>"
    if len(message_id) > 512:
        return f"<hashed-{hashlib.sha256(message_id.encode()).hexdigest()}@local>"
    return message_id


def parse_email(uid: int, raw_message: bytes) -> ParsedEmail:
    msg = message_from_bytes(raw_message, policy=policy.default)

    sender_name, sender_email = parseaddr(str(msg.get("From", "")))
    text, html = _extract_bodies(msg)
    # Düz metin varsa onu tercih et, yoksa HTML'den metin üret
    cleaned = clean_text(text) or clean_text(html)

    attachment_text, attachments = _extract_attachments(msg)
    photo = None
    for item in attachments:
        if item["content_type"] == "application/pdf":
            photo = _extract_photo(item["data"])
            if photo:
                break
    return ParsedEmail(
        uid=uid,
        message_id=_normalize_message_id(raw_message, msg.get("Message-ID")),
        sender_name=sender_name[:255],
        sender_email=sender_email[:320],
        subject=str(msg.get("Subject", "")).replace("\x00", "")[:998],
        sent_at=_parse_date(msg.get("Date")),
        body_text=text,
        body_html=html,
        clean_text=cleaned,
        attachment_text=attachment_text,
        attachments=attachments,
        photo=photo,
    )


# ---------------------------------------------------------------- Kayıt
def save_email(
    company: Company, config: ImapConfig, uid_validity: int, parsed: ParsedEmail
) -> bool:
    """E-postayı sınıflandırıp kaydeder.

    Dönüş: True = kaydedildi, False = yinelenen kayıt, None = veritabanı hatası.
    Hata fırlatmaz; yarım kalan ek dosyaları storage'dan temizler.
    """
    classification_text = (
        f"{parsed.subject}\n{parsed.clean_text or parsed.body_text}\n{parsed.attachment_text}"
    )
    profile = getattr(company, "workspace_profile", "hr")
    from applications.decision import build_decision
    from applications.taxonomy import is_valid_category, is_valid_company_category

    category, confidence, reasons, decision_trace = build_decision(
        classification_text,
        profile=profile,
        company=company,
        sender=parsed.sender_email,
    )
    valid = (
        is_valid_company_category(company, category)
        if profile == "custom"
        else is_valid_category(profile, category)
    )
    if not valid:
        category, confidence, reasons = "", 0.0, []
    saved_files = []
    try:
        with transaction.atomic():  # IntegrityError sonrası bağlantı bozulmasın
            extracted = extract_structured(classification_text)
            application = EmailApplication.objects.create(
                company=company,
                status=default_status_key(company),
                mailbox=config.mailbox,
                uid_validity=uid_validity,
                uid=parsed.uid,
                message_id=parsed.message_id,
                sender_name=parsed.sender_name,
                sender_email=parsed.sender_email,
                subject=parsed.subject,
                sent_at=parsed.sent_at,
                body_text=parsed.body_text,
                body_html=parsed.body_html,
                clean_text=parsed.clean_text,
                attachment_text=parsed.attachment_text,
                predicted_category=category,
                confidence_score=confidence if category else None,
                prediction_reason=reasons,
                extracted_data=extracted,
                attachment_count=len(parsed.attachments or []),
                source=EmailApplication.Source.IMAP,
                decision_trace=decision_trace,
            )
            ProcessingEvent.objects.bulk_create(
                [
                    ProcessingEvent(
                        application=application,
                        step=ProcessingEvent.Step.FETCHED,
                        detail={
                            "mailbox": config.mailbox,
                            "uid": parsed.uid,
                            "uid_validity": uid_validity,
                            "host": config.host,
                        },
                    ),
                    ProcessingEvent(
                        application=application,
                        step=ProcessingEvent.Step.PARSED,
                        detail={
                            "subject": parsed.subject,
                            "sender_email": parsed.sender_email,
                            "body_chars": len(parsed.body_text or ""),
                            "html_chars": len(parsed.body_html or ""),
                            "message_id": parsed.message_id,
                        },
                    ),
                    ProcessingEvent(
                        application=application,
                        step=ProcessingEvent.Step.ATTACHMENT_EXTRACTED,
                        detail={
                            "count": len(parsed.attachments or []),
                            "filenames": [a["filename"] for a in (parsed.attachments or [])],
                            "text_chars": len(parsed.attachment_text or ""),
                        },
                    ),
                    ProcessingEvent(
                        application=application,
                        step=ProcessingEvent.Step.CLEANED,
                        detail={"chars": len(parsed.clean_text or "")},
                    ),
                    ProcessingEvent(
                        application=application,
                        step=ProcessingEvent.Step.CLASSIFIED,
                        detail={
                            "adapter": adapter_label(classification_text, profile),
                            "category": category or "Sınıflandırılmamış",
                            "confidence": confidence if category else 0,
                            "reasons": reasons,
                        },
                    ),
                    ProcessingEvent(
                        application=application,
                        step=ProcessingEvent.Step.EXTRACTED,
                        detail={
                            "phone_found": bool(extracted.get("phone")),
                            "skills_count": len(extracted.get("skills") or []),
                            "experience_years": extracted.get("experience_years"),
                        },
                    ),
                    ProcessingEvent(
                        application=application,
                        step=ProcessingEvent.Step.SAVED,
                        detail={"source": "imap"},
                    ),
                ]
            )
            for item in parsed.attachments or []:
                safe_name = os.path.basename(item["filename"])[:255] or "ek"
                attachment = ApplicationAttachment(
                    application=application,
                    filename=safe_name,
                    content_type=item["content_type"],
                    size=len(item["data"]),
                )
                attachment.file.save(safe_name, ContentFile(item["data"]), save=False)
                saved_files.append(attachment)
                attachment.save()
            if parsed.photo:
                photo_row = save_photo_attachment(application, parsed.photo)
                if photo_row is not None:
                    saved_files.append(photo_row)
            PredictionHistory.objects.create(
                application=application,
                kind=PredictionHistory.Kind.AUTO,
                new_category=category,
                confidence_score=confidence if category else None,
            )
        return True
    except IntegrityError as exc:
        _cleanup_saved_files(saved_files)
        if _is_duplicate_integrity_error(exc):
            logger.info(
                "Yinelenen e-posta atlandı: uid=%s id=%s",
                parsed.uid,
                parsed.message_id,
            )
            return False
        logger.exception("E-posta kaydedilemedi (bütünlük hatası): uid=%s", parsed.uid)
        raise
    except DatabaseError:
        logger.exception("E-posta kaydedilemedi: uid=%s", parsed.uid)
        _cleanup_saved_files(saved_files)
        return None
    except Exception:
        logger.exception("E-posta işlenemedi: uid=%s", parsed.uid)
        _cleanup_saved_files(saved_files)
        raise


_DUPLICATE_CONSTRAINTS = (
    "uniq_app_company_message_id",
    "uniq_app_company_mailbox_uid",
)


def _is_duplicate_integrity_error(exc: IntegrityError) -> bool:
    """Yalnızca bilinen benzersizlik kısıtlarını yinelenen e-posta sayar."""
    cause = getattr(exc, "__cause__", None)
    diag = getattr(cause, "diag", None)
    constraint = getattr(diag, "constraint_name", None) or ""
    if constraint in _DUPLICATE_CONSTRAINTS:
        return True
    message = str(exc).lower()
    if any(name in message for name in _DUPLICATE_CONSTRAINTS):
        return True
    # SQLite: "UNIQUE constraint failed: <tablo>.message_id" / ".uid"
    return "unique constraint failed" in message and (
        "message_id" in message or "mailbox" in message or ".uid" in message
    )


def _cleanup_saved_files(rows):
    """Transaction geri alınınca storage'a yazılmış sahipsiz ek dosyaları siler."""
    for row in rows:
        try:
            if row.file:
                row.file.delete(save=False)
        except Exception:
            logger.warning("Sahipsiz ek temizlenemedi", exc_info=True)


# ---------------------------------------------------------------- Başvuru filtresi (v2)
# Kural (herhangi biri yeterli):  a) belge eki (PDF/TXT/DOC…)  b) konuda güçlü
# başvuru ifadesi  c) gövdenin ilk 800 karakterinde başvuru niyeti.
# Buna karşılık bülten/bildirim gönderenleri (no-reply, newsletter,
# notifications…) kural b/c'yi geçemez; belge eki varsa her zaman geçer.
# Gerekçe: v1 gövde genelinde geniş kelime taraması yaptığı için pazarlama
# maillerinin alt bilgi metinlerindeki "career/position/application"
# kelimeleri yanlış pozitif üretiyordu (canlı kutuda 30/30 çöp geçti).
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
    # Birinci sahis niyet: "son basvuru tarihi" gibi duyuru dili gecemez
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

# Bülten/bildirim gönderen kalıpları (kullanıcı adı + alan adı birlikte)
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

_DOCUMENT_CONTENT_TYPES = {
    "application/pdf",
    "text/plain",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.oasis.opendocument.text",
    "application/rtf",
}

_DOCUMENT_EXTENSIONS = (".pdf", ".txt", ".doc", ".docx", ".odt", ".rtf")


def _filter_normalize(text: str) -> str:
    return (text or "").replace("İ", "i").replace("I", "ı").lower()


def _has_document_attachment(parsed: ParsedEmail) -> bool:
    for item in parsed.attachments or []:
        filename = _filter_normalize(item.get("filename", ""))
        if item.get("content_type") in _DOCUMENT_CONTENT_TYPES or filename.endswith(
            _DOCUMENT_EXTENSIONS
        ):
            return True
    return False


def _looks_like_job_application(parsed: ParsedEmail) -> bool:
    """Hızlı ön eleme; bkz. bölüm başlığı. Yanlış pozitif kabul,
    yanlış negatif (kaçan gerçek başvuru) kabul edilmez."""
    if _has_document_attachment(parsed):
        return True

    sender = _filter_normalize(parsed.sender_email)
    if any(pattern in sender for pattern in SENDER_DENY_SUBSTRINGS):
        return False

    subject = _filter_normalize(parsed.subject)
    if any(keyword in subject for keyword in SUBJECT_KEYWORDS):
        return True

    body_head = _filter_normalize((parsed.clean_text or parsed.body_text or "")[:800])
    return any(phrase in body_head for phrase in BODY_INTENT_PHRASES)


# ---------------------------------------------------------------- Ana akış
def _should_skip_message(company: Company, parsed: ParsedEmail) -> bool:
    """İş başvurusu filtresi yalnızca hr profilinde uygulanır.

    Öğrenci profilinde genel postalar (bülten/reklam dahil) sınıflandırılmak
    üzere geçer; böylece "Bülten & Gürültü" şeridi de canlı görünür.
    """
    profile = getattr(company, "workspace_profile", "hr")
    if profile == "student":
        return False
    if profile == "custom":
        settings_obj = getattr(company, "workspace_settings", None)
        if settings_obj is None:
            return False
        sender = (parsed.sender_email or "").lower()
        subject = (parsed.subject or "").lower()
        for pattern in settings_obj.blocked_patterns or []:
            pat = (pattern or "").lower()
            if pat and (pat in sender or pat in subject):
                return True
        allowed = [
            d.strip().lower().lstrip("@")
            for d in (settings_obj.allowed_domains or [])
            if d and d.strip()
        ]
        if allowed:
            sender_domain = sender.rsplit("@", 1)[1] if "@" in sender else ""
            if not any(
                sender_domain == domain or sender_domain.endswith("." + domain)
                for domain in allowed
            ):
                return True
        if settings_obj.require_attachment and not parsed.attachments:
            return True
        return False
    return not _looks_like_job_application(parsed)


def fetch_new_emails(company: Company, config: ImapConfig, limit: int = 100) -> dict:
    """İmleçten sonraki ``limit`` postayı eski→yeni işler; başvuru filtresi uygular.

    ImapCursor (şirket + posta kutusu + UIDVALIDITY) filtrelenen/atlanan
    postalar dahil ilerler; aynı postalar tekrar çekilmez. Kaydetme hatası
    olursa imleç ilerlemez ve sonraki çalıştırma aynı UID'den devam eder.
    Özet: ``{fetched, saved, filtered, duplicates, failed}``.
    """
    summary = {"fetched": 0, "saved": 0, "filtered": 0, "duplicates": 0, "failed": 0}
    conn = None
    cursor = None
    processed_uid = None
    lock = None
    try:
        conn = connect(config)
        uid_validity = _select_mailbox(conn, config.mailbox)
        cursor, _ = ImapCursor.objects.get_or_create(
            company=company,
            mailbox=config.mailbox,
            uid_validity=uid_validity,
        )
        last_uid = cursor.last_uid or 0
        saved_max = (
            EmailApplication.objects.filter(
                company=company, mailbox=config.mailbox, uid_validity=uid_validity
            ).aggregate(m=Max("uid"))["m"]
            or 0
        )
        start = max(last_uid, saved_max) + 1

        # "N:*" sunucuda en az bir (son) mesajı her zaman döndürür, bu yüzden filtreliyoruz
        typ, data = conn.uid("SEARCH", None, f"UID {start}:*")
        if typ != "OK":
            raise ImapServiceError("UID araması başarısız.")
        uids = sorted(
            (int(u) for u in data[0].split() if int(u) >= start)
        )[:limit]

        for uid in uids:
            try:
                typ, msg_data = conn.uid("FETCH", str(uid), "(BODY.PEEK[])")
                if typ != "OK":
                    summary["failed"] += 1
                    break
                raw = next(
                    (item[1] for item in msg_data if isinstance(item, tuple)), None
                )
                if not raw:
                    summary["failed"] += 1
                    break
                summary["fetched"] += 1
                parsed = parse_email(uid, raw)
                if _should_skip_message(company, parsed):
                    summary["filtered"] += 1
                    processed_uid = uid
                    continue
                result = save_email(company, config, uid_validity, parsed)
                if result is True:
                    summary["saved"] += 1
                    processed_uid = uid
                elif result is False:
                    summary["duplicates"] += 1
                    processed_uid = uid
                else:
                    summary["failed"] += 1
                    break
            except (imaplib.IMAP4.abort, socket.timeout, TimeoutError, ConnectionError, ssl.SSLError) as exc:
                # Bağlantı koptu: işlenenlere kadar imleç kaydedilir, kalanlar sonraki çalıştırmada
                raise ImapConnectionError(f"Bağlantı koptu (UID {uid}): {exc}") from exc
            except Exception:
                # Mesaja özgü bozuk içerik/ek işleme hatası sonraki mailleri kilitlemesin.
                logger.exception("Mesaj işlenemedi, atlandı: uid=%s", uid)
                summary["failed"] += 1
                processed_uid = uid
                continue
        return summary

    except (imaplib.IMAP4.abort, socket.timeout, TimeoutError, ConnectionError, ssl.SSLError) as exc:
        raise ImapConnectionError(f"IMAP bağlantı hatası: {exc}") from exc
    except imaplib.IMAP4.error as exc:
        raise ImapServiceError(f"IMAP protokol hatası: {exc}") from exc
    finally:
        if cursor is not None and processed_uid is not None:
            try:
                # Monotonik ilerleme: eşzamanlı senkron imleci geri saramaz.
                ImapCursor.objects.filter(
                    pk=cursor.pk, last_uid__lt=processed_uid
                ).update(last_uid=processed_uid, updated_at=timezone_now())
            except DatabaseError:
                logger.warning("IMAP imleci güncellenemedi", exc_info=True)
        if conn is not None:
            _safe_logout(conn)


def timezone_now():
    from django.utils import timezone

    return timezone.now()
