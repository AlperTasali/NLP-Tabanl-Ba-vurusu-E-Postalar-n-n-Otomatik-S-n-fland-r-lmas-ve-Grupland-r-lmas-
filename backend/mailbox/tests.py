from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Role
from companies.models import Company

from . import crypto
from .imap_service import (
    ImapAuthenticationError,
    ParsedEmail,
    _looks_like_job_application,
    clean_text,
    parse_email,
)
from .models import ImapCompanyConfig

User = get_user_model()

RAW_EMAIL = (
    b"From: =?utf-8?b?QXnFn2UgWcSxbG1heg==?= <ayse@ornek.com>\r\n"
    b"To: ik@sirket.com\r\n"
    b"Subject: Frontend Developer Is Basvurusu\r\n"
    b"Date: Mon, 01 Dec 2025 10:00:00 +0300\r\n"
    b"Message-ID: <test-123@ornek.com>\r\n"
    b"Content-Type: text/plain; charset=utf-8\r\n"
    b"\r\n"
    + "Merhaba, React ile frontend geliştirdim.\r\n".encode("utf-8")
)


class CryptoTests(TestCase):
    def test_roundtrip(self):
        token = crypto.encrypt("s3cr3t-parola")
        self.assertNotEqual(token, "s3cr3t-parola")
        self.assertEqual(crypto.decrypt(token), "s3cr3t-parola")

    def test_empty(self):
        self.assertEqual(crypto.encrypt(""), "")
        self.assertEqual(crypto.decrypt(""), "")

    def test_invalid_token_returns_empty(self):
        self.assertEqual(crypto.decrypt("bozuk-token"), "")


class ImapParseTests(TestCase):
    def test_parse_email_fields(self):
        parsed = parse_email(42, RAW_EMAIL)
        self.assertEqual(parsed.uid, 42)
        self.assertEqual(parsed.sender_email, "ayse@ornek.com")
        self.assertEqual(parsed.sender_name, "Ayşe Yılmaz")
        self.assertEqual(parsed.message_id, "<test-123@ornek.com>")
        self.assertIn("Frontend Developer", parsed.subject)
        self.assertIn("React", parsed.clean_text)
        self.assertIsNotNone(parsed.sent_at)

    def test_clean_text_strips_html_and_whitespace(self):
        raw = "<html><body><p> Merhaba   <b>dünya</b> </p><script>x()</script></body></html>"
        cleaned = clean_text(raw)
        self.assertIn("Merhaba", cleaned)
        self.assertIn("dünya", cleaned)
        self.assertNotIn("<p>", cleaned)
        self.assertNotIn("x()", cleaned)


def _make_pdf(lines):
    """Test için tek sayfalık minimal PDF üretir (xref ofsetleri doğru)."""
    def esc(s):
        return s.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")

    content_parts = ["BT /F1 24 Tf 14 TL 72 720 Td"]
    for line in lines:
        content_parts.append(f"({esc(line)}) Tj T*")
    content_parts.append("ET")
    stream = "\n".join(content_parts).encode("ascii")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_start = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_start}\n%%EOF\n"
    ).encode()
    return bytes(out)


class JobApplicationFilterTests(TestCase):
    def _parsed(self, subject="", body="", sender_email="a@ornek.com", attachments=None):
        return ParsedEmail(
            uid=1,
            message_id="<f@ornek.com>",
            sender_name="Ali Veli",
            sender_email=sender_email,
            subject=subject,
            sent_at=None,
            body_text=body,
            body_html="",
            clean_text=body,
            attachments=attachments or [],
        )

    def test_subject_keyword_matches(self):
        parsed = self._parsed(subject="Backend Developer İş Başvurusu")
        self.assertTrue(_looks_like_job_application(parsed))

    def test_body_keyword_matches_turkish(self):
        parsed = self._parsed(
            subject="Merhaba", body="Pozisyonunuza başvurmak istiyorum, CV ektedir."
        )
        self.assertTrue(_looks_like_job_application(parsed))

    def test_english_resume_matches(self):
        parsed = self._parsed(subject="My resume", body="I am applying for the role.")
        self.assertTrue(_looks_like_job_application(parsed))

    def test_pdf_attachment_catchall(self):
        parsed = self._parsed(
            subject="Merhaba",
            body="Ek dosyamı incelemenizi rica ederim.",
            attachments=[
                {"filename": "cv.pdf", "content_type": "application/pdf", "data": b"%PDF"}
            ],
        )
        self.assertTrue(_looks_like_job_application(parsed))

    def test_job_board_notification_filtered(self):
        # v2: is platformu bildirimleri dogrudan basvuru degildir
        parsed = self._parsed(
            subject="Yeni aday bildirimi",
            body="Profilinizle eslesen yeni adaylar var.",
            sender_email="bildirim@kariyer.net",
        )
        self.assertFalse(_looks_like_job_application(parsed))

    def test_newsletter_application_subject_filtered(self):
        # Konuda "basvuru" gecse de bulten gondereni elenir (etkinlik duyurusu)
        parsed = self._parsed(
            subject="Brandstorm Başvuruları Devam Ediyor! Hemen Başvur",
            body="Programımıza başvurular başladı, fırsatları yakala.",
            sender_email="newsletter@youthall.com",
        )
        self.assertFalse(_looks_like_job_application(parsed))

    def test_noreply_promo_filtered(self):
        parsed = self._parsed(
            subject="Mektubunuz var.",
            body="Bu hafta en iyi pozisyonları keşfet, hemen izlemeye başla.",
            sender_email="no-reply@info.hbomax.com",
        )
        self.assertFalse(_looks_like_job_application(parsed))

    def test_event_deadline_body_filtered(self):
        # "Son basvuru tarihi..." duyuru dili birinci sahis niyet degildir
        parsed = self._parsed(
            subject="ING Hubs ile Tanışmaya Hazır mısın?",
            body="Gün boyu oturumlar, networking ve ödüllü Kahoot. Son başvuru 21 Aralık.",
            sender_email="helloworld@coderspace.io",
        )
        self.assertFalse(_looks_like_job_application(parsed))

    def test_body_cv_short_application_matches(self):
        parsed = self._parsed(
            subject="test",
            body="tasnif cv backend başvuru",
            sender_email="iletisim@etkinlikcepte.com.tr",
        )
        self.assertTrue(_looks_like_job_application(parsed))

    def test_newsletter_cv_body_still_filtered(self):
        parsed = self._parsed(
            subject="Haftalık kariyer bülteni",
            body="CV şablonlarını indir, başvuru ipuçlarına göz at.",
            sender_email="newsletter@ornek.com",
        )
        self.assertFalse(_looks_like_job_application(parsed))

    def test_junk_mail_filtered_out(self):
        parsed = self._parsed(
            subject="Haftalik ekip raporu",
            body="Toplanti notlari ve bu haftanin gorev listesi ektedir.",
        )
        self.assertFalse(_looks_like_job_application(parsed))


def _make_pdf_with_image():
    """İçinde 8x8 kırmızı görüntü olan minimal PDF üretir."""
    import zlib

    raw = b"".join(b"\xff\x00\x00" * 8 for _ in range(8))
    comp = zlib.compress(raw)
    stream = b"q 100 0 0 100 72 650 cm /Im1 Do Q"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /XObject << /Im1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /XObject /Subtype /Image /Width 8 /Height 8 /ColorSpace /DeviceRGB "
        b"/BitsPerComponent 8 /Filter /FlateDecode /Length " + str(len(comp)).encode() + b" >>\nstream\n" + comp + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode() + b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref}\n%%EOF\n"
    ).encode()
    return bytes(out)


class PdfAttachmentTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="PDF Şirketi", email="pdf@test.com")

    def test_parse_email_extracts_pdf_text(self):
        from email.message import EmailMessage

        pdf = _make_pdf(["Frontend Developer CV", "React TypeScript CSS Html deneyimi"])
        msg = EmailMessage()
        msg["From"] = "Aday <aday@ornek.com>"
        msg["Subject"] = "Is basvurusu"
        msg["Message-ID"] = "<pdf-test-1@ornek.com>"
        msg.set_content("Merhaba, CV dosyam ektedir.")
        msg.add_attachment(pdf, maintype="application", subtype="pdf", filename="cv.pdf")

        parsed = parse_email(7, msg.as_bytes())
        self.assertIn("React", parsed.attachment_text)
        self.assertIn("cv.pdf", parsed.attachment_text)

    def test_save_email_classifies_from_pdf_content(self):
        from email.message import EmailMessage

        from applications.models import EmailApplication

        from .imap_service import ImapConfig, save_email

        pdf = _make_pdf(["Backend Developer CV", "Django PostgreSQL REST API deneyimi"])
        msg = EmailMessage()
        msg["From"] = "Aday <aday@ornek.com>"
        msg["Subject"] = "Basvuru"
        msg["Message-ID"] = "<pdf-test-2@ornek.com>"
        msg.set_content("Merhaba, ozgecmisim ektedir.")  # govde ipucu vermez; sinif PDF'ten
        msg.add_attachment(pdf, maintype="application", subtype="pdf", filename="cv.pdf")

        parsed = parse_email(9, msg.as_bytes())
        config = ImapConfig(host="imap.test", username="u", password="p")
        self.assertTrue(save_email(self.company, config, 111, parsed))

        app = EmailApplication.objects.get(company=self.company)
        self.assertEqual(app.predicted_category, "Backend Developer")
        self.assertIn("Django", app.attachment_text)

        # Ayni posta ikinci kez kaydolmaz
        self.assertFalse(save_email(self.company, config, 111, parsed))

    def test_extract_photo_and_save_as_attachment(self):
        from email.message import EmailMessage

        from applications.models import ApplicationAttachment

        from .imap_service import ImapConfig, _extract_photo, save_email

        pdf = _make_pdf_with_image()
        photo = _extract_photo(pdf)
        self.assertIsNotNone(photo)
        filename, data, content_type = photo
        self.assertTrue(content_type.startswith("image/"))
        self.assertGreater(len(data), 0)

        msg = EmailMessage()
        msg["From"] = "Aday <aday@ornek.com>"
        msg["Subject"] = "Basvuru"
        msg["Message-ID"] = "<pdf-photo-1@ornek.com>"
        msg.set_content("Merhaba, CV dosyam ektedir.")
        msg.add_attachment(pdf, maintype="application", subtype="pdf", filename="cv.pdf")

        parsed = parse_email(11, msg.as_bytes())
        self.assertIsNotNone(parsed.photo)
        config = ImapConfig(host="imap.test", username="u", password="p")
        self.assertTrue(save_email(self.company, config, 222, parsed))

        image_rows = ApplicationAttachment.objects.filter(
            application__company=self.company, content_type__startswith="image/"
        )
        self.assertEqual(image_rows.count(), 1)


class ImapSettingsApiTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(name="A Şirketi", email="a@test.com")
        self.company_b = Company.objects.create(name="B Şirketi", email="b@test.com")
        self.role = Role.objects.create(code="admin", name="Admin")
        self.host_patcher = patch(
            "mailbox.views.validate_imap_host", side_effect=lambda host: host
        )
        self.host_patcher.start()
        self.addCleanup(self.host_patcher.stop)
        self.user_a = User.objects.create_user(
            email="a@test.com", password="GucluParola123!",
            company=self.company_a, role=self.role,
        )
        self.user_b = User.objects.create_user(
            email="b@test.com", password="GucluParola123!",
            company=self.company_b, role=self.role,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user_a)

    def test_get_defaults_when_no_config(self):
        res = self.client.get("/api/mailbox/settings/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["port"], 993)
        self.assertFalse(res.data["password_set"])

    def test_put_saves_encrypted_and_masks(self):
        res = self.client.put(
            "/api/mailbox/settings/",
            {
                "host": "imap.ornek.com",
                "port": 993,
                "username": "ik@ornek.com",
                "password": "gizli-sifre",
                "folder": "INBOX",
                "use_ssl": True,
            },
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(res.data["password_set"])
        self.assertNotIn("password", res.data)

        config = ImapCompanyConfig.objects.get(company=self.company_a)
        self.assertNotEqual(config.password_encrypted, "gizli-sifre")
        self.assertEqual(crypto.decrypt(config.password_encrypted), "gizli-sifre")

    def test_put_same_host_empty_password_keeps_existing(self):
        self.client.put(
            "/api/mailbox/settings/",
            {"host": "imap.ornek.com", "username": "ik@ornek.com", "password": "gizli-sifre"},
            format="json",
        )
        res = self.client.put(
            "/api/mailbox/settings/",
            {"folder": "Arsiv"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        config = ImapCompanyConfig.objects.get(company=self.company_a)
        self.assertEqual(config.folder, "Arsiv")
        self.assertEqual(crypto.decrypt(config.password_encrypted), "gizli-sifre")

    def test_put_host_change_requires_new_password(self):
        self.client.put(
            "/api/mailbox/settings/",
            {"host": "imap.ornek.com", "username": "ik@ornek.com", "password": "gizli-sifre"},
            format="json",
        )
        res = self.client.put(
            "/api/mailbox/settings/",
            {"host": "imap.yeni.com"},
            format="json",
        )
        self.assertEqual(res.status_code, 400, res.content)
        self.assertIn("password", res.data)
        config = ImapCompanyConfig.objects.get(company=self.company_a)
        self.assertEqual(config.host, "imap.ornek.com")

    def test_any_company_user_can_access_imap_endpoints(self):
        plain = Role.objects.create(code="user", name="User")
        self.user_a.role = plain
        self.user_a.save(update_fields=["role"])
        res = self.client.get("/api/mailbox/settings/")
        self.assertEqual(res.status_code, 200)
        res = self.client.post("/api/mailbox/sync/", {}, format="json")
        self.assertEqual(res.status_code, 400)  # ayar yok: 403 değil

    def test_private_imap_hosts_rejected(self):
        from .security import InvalidImapHost, validate_imap_host

        self.host_patcher.stop()
        self.addCleanup(lambda: None)
        for host in ("localhost", "127.0.0.1", "169.254.169.254", "10.0.0.5", "imap.local"):
            with self.assertRaises(InvalidImapHost, msg=host):
                validate_imap_host(host)

    def test_settings_isolated_per_company(self):
        ImapCompanyConfig.objects.create(
            company=self.company_a, host="imap-a.ornek.com", username="a@ornek.com"
        )
        self.client.force_authenticate(self.user_b)
        res = self.client.get("/api/mailbox/settings/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["host"], "")  # B şirketinin config'i yok, A'nınki görünmez

    def test_test_connection_success_with_mock(self):
        with patch("mailbox.views.connect") as mock_connect:
            mock_connect.return_value.logout.return_value = None
            res = self.client.post(
                "/api/mailbox/test-connection/",
                {
                    "host": "imap.ornek.com",
                    "port": 993,
                    "username": "ik@ornek.com",
                    "password": "x",
                },
                format="json",
            )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(res.data["success"])

    def test_test_connection_auth_failure(self):
        with patch(
            "mailbox.views.connect",
            side_effect=ImapAuthenticationError("auth failed"),
        ):
            res = self.client.post(
                "/api/mailbox/test-connection/",
                {
                    "host": "imap.ornek.com",
                    "username": "ik@ornek.com",
                    "password": "yanlis",
                },
                format="json",
            )
        self.assertEqual(res.status_code, 400)

    def test_sync_requires_saved_config(self):
        res = self.client.post("/api/mailbox/sync/", {}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_sync_updates_last_sync(self):
        ImapCompanyConfig.objects.create(
            company=self.company_a,
            host="imap.ornek.com",
            username="ik@ornek.com",
            password_encrypted=crypto.encrypt("gizli"),
        )
        with patch(
            "mailbox.views.fetch_new_emails",
            return_value={"fetched": 2, "saved": 1, "duplicates": 1, "failed": 0},
        ):
            res = self.client.post("/api/mailbox/sync/", {}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["saved"], 1)
        config = ImapCompanyConfig.objects.get(company=self.company_a)
        self.assertIsNotNone(config.last_sync_at)


class BackendP0RegressionTests(TestCase):
    """SSRF pinleme, klasör enjeksiyonu, TLS downgrade ve hata ayrımı testleri."""

    def setUp(self):
        self.company = Company.objects.create(name="P0 Şirketi", email="p0@test.com")
        self.role = Role.objects.create(code="admin", name="Admin")
        self.user = User.objects.create_user(
            email="p0-admin@test.com",
            password="GucluParola123!",
            company=self.company,
            role=self.role,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_mailbox_name_injection_rejected(self):
        from .security import InvalidMailboxName, validate_mailbox_name

        for value in ("INBOX\r\nLOGOUT", "INBOX\nA", "Bo\x00x", 'Gelen "Kutusu"', "a\\b"):
            with self.assertRaises(InvalidMailboxName, msg=repr(value)):
                validate_mailbox_name(value)
        self.assertEqual(validate_mailbox_name("  "), "INBOX")

    def test_settings_folder_injection_rejected(self):
        with patch("mailbox.views.validate_imap_host", side_effect=lambda host: host):
            res = self.client.put(
                "/api/mailbox/settings/",
                {
                    "host": "imap.ornek.com",
                    "username": "ik@ornek.com",
                    "password": "gizli",
                    "folder": "INBOX\r\nLOGOUT",
                },
                format="json",
            )
        self.assertEqual(res.status_code, 400, res.content)
        self.assertIn("folder", res.data)

    def test_tls_and_port_change_requires_new_password(self):
        ImapCompanyConfig.objects.create(
            company=self.company,
            host="imap.ornek.com",
            port=993,
            username="ik@ornek.com",
            password_encrypted=crypto.encrypt("gizli"),
            use_ssl=True,
        )
        with patch("mailbox.views.validate_imap_host", side_effect=lambda host: host):
            downgrade = self.client.put(
                "/api/mailbox/settings/", {"use_ssl": False}, format="json"
            )
            port_change = self.client.put(
                "/api/mailbox/settings/", {"port": 143}, format="json"
            )
            accepted = self.client.put(
                "/api/mailbox/settings/",
                {"use_ssl": False, "password": "yeni-gizli"},
                format="json",
            )
        self.assertEqual(downgrade.status_code, 400, downgrade.content)
        self.assertEqual(port_change.status_code, 400, port_change.content)
        self.assertEqual(accepted.status_code, 200, accepted.content)
        config = ImapCompanyConfig.objects.get(company=self.company)
        self.assertFalse(config.use_ssl)
        self.assertEqual(crypto.decrypt(config.password_encrypted), "yeni-gizli")

    def test_pinned_connection_uses_resolved_ip(self):
        from .imap_service import _connect_pinned

        with patch("mailbox.imap_service.socket.create_connection") as create:
            create.return_value = object()
            result = _connect_pinned(["93.184.216.34"], 993, 10)
        self.assertIsNotNone(result)
        create.assert_called_once_with(("93.184.216.34", 993), 10)

    def test_fetch_logs_filtered_mail_for_terminal(self):
        from applications.models import ProcessingEvent
        from .imap_service import ImapConfig, fetch_new_emails

        company = Company.objects.create(
            name="Filtre Akış", email="filtre-akis@test.com"
        )
        raw = (
            b"From: Bulten <bulten@magaza.com>\r\n"
            b"Subject: Hafta sonu kampanyasi\r\n"
            b"Message-ID: <filtered-1@local>\r\n"
            b"Content-Type: text/plain; charset=utf-8\r\n"
            b"\r\n"
            b"Indirim var.\r\n"
        )
        conn = MagicMock()
        conn.select.return_value = ("OK", [b""])
        conn.response.return_value = ("UIDVALIDITY", [b"77"])
        conn.uid.side_effect = [
            ("OK", [b"5"]),
            ("OK", [(b"1 (BODY[] {1})", raw)]),
        ]
        config = ImapConfig(host="imap.ornek.com", username="u", password="p")
        with patch("mailbox.imap_service.connect", return_value=conn):
            summary = fetch_new_emails(company, config)
        self.assertEqual(summary["filtered"], 1)
        self.assertEqual(summary["saved"], 0)
        event = ProcessingEvent.objects.get(
            company=company, step=ProcessingEvent.Step.FILTERED
        )
        self.assertIsNone(event.application_id)
        self.assertEqual(event.subject, "Hafta sonu kampanyasi")
        self.assertEqual(event.sender_email, "bulten@magaza.com")
        self.assertFalse(event.detail["kept"])
        self.assertIn("Başvuru", event.detail["reason"])

    def test_unknown_charset_attachment_does_not_raise(self):
        from email.message import EmailMessage

        from .imap_service import _extract_attachments

        msg = EmailMessage()
        msg["Subject"] = "Ek"
        msg.set_content("govde")
        msg.add_attachment(
            b"merhaba", maintype="text", subtype="plain", filename="not.txt", params={"charset": "x-bilinmeyen"}
        )
        text, items = _extract_attachments(msg)
        self.assertEqual(len(items), 1)
        self.assertIn("merhaba", text)

    def test_integrity_error_classification(self):
        from django.db import IntegrityError

        from .imap_service import _is_duplicate_integrity_error

        self.assertTrue(
            _is_duplicate_integrity_error(
                IntegrityError("UNIQUE constraint failed: applications_emailapplication.message_id")
            )
        )
        self.assertFalse(
            _is_duplicate_integrity_error(IntegrityError("FOREIGN KEY constraint failed"))
        )

class ProfileAndTemplateFilterTests(TestCase):
    """Profil ve Atölye şablonu filtreleri: ilgisiz kutuyu Kanban'a dökmemeli."""

    def _parsed(self, **overrides):
        data = {
            "uid": 1,
            "message_id": "<f@ornek.com>",
            "sender_name": "Gönderen",
            "sender_email": "bilgi@ornek.com",
            "subject": "",
            "sent_at": None,
            "body_text": "",
            "body_html": "",
            "clean_text": "",
        }
        data.update(overrides)
        return ParsedEmail(**data)

    def test_student_filters_promos_but_keeps_academic_mail(self):
        from .imap_service import _should_skip_message

        company = Company.objects.create(
            name="Öğrenci Filtre", email="ogrenci-filtre@test.com",
            workspace_profile="student",
        )
        promo = self._parsed(
            sender_email="bulten@magaza.com",
            subject="Bu hafta kampanya",
            body_text="İndirim var",
            clean_text="İndirim var",
        )
        self.assertTrue(_should_skip_message(company, promo))

        exam = self._parsed(
            sender_email="hoca@uni.edu.tr",
            subject="Vize sınavı duyurusu",
            body_text="Sınav programı ektedir.",
            clean_text="Sınav programı ektedir.",
        )
        self.assertFalse(_should_skip_message(company, exam))

        external_exam = self._parsed(
            sender_email="hoca@gmail.com",
            subject="Ödev teslim tarihi",
            body_text="Laboratuvar raporu uzatıldı.",
            clean_text="Laboratuvar raporu uzatıldı.",
        )
        self.assertFalse(_should_skip_message(company, external_exam))

    def test_custom_template_matches_category_rules(self):
        from applications.models import WorkspaceCategory, WorkspaceSettings
        from .imap_service import _should_skip_message

        company = Company.objects.create(
            name="Custom Şablon", email="custom-sablon@test.com",
            workspace_profile="custom",
        )
        WorkspaceSettings.objects.create(
            company=company,
            allowed_domains=[],
            blocked_patterns=["unsubscribe", "newsletter"],
            require_attachment=False,
        )
        WorkspaceCategory.objects.create(
            company=company,
            code="CUSTOM_1",
            label="Fatura",
            description="Fatura ve ödeme bildirimleri",
            color_key="backend",
            keywords=["fatura", "ödeme"],
            sender_patterns=["@banka.com"],
            position=1,
        )
        WorkspaceCategory.objects.create(
            company=company,
            code="CUSTOM_2",
            label="Teklif",
            description="Yeni iş teklifi",
            color_key="data",
            keywords=["teklif"],
            sender_patterns=[],
            position=2,
        )

        keyword_mail = self._parsed(subject="Aralık faturası", body_text="Fatura ektedir.")
        self.assertFalse(_should_skip_message(company, keyword_mail))

        sender_mail = self._parsed(
            sender_email="bildirim@banka.com", subject="Hesap hareketi", body_text="Bilgi"
        )
        self.assertFalse(_should_skip_message(company, sender_mail))

        irrelevant = self._parsed(
            sender_email="promo@magaza.com",
            subject="Kampanya indirimi",
            body_text="Hemen kaçırma",
        )
        self.assertTrue(_should_skip_message(company, irrelevant))

        blocked = self._parsed(
            subject="Fatura bilgisi", body_text="Abonelikten çıkın",
            sender_email="newsletter@banka.com",
        )
        self.assertTrue(_should_skip_message(company, blocked))

    def test_github_template_accepts_github_skips_unrelated(self):
        from applications.models import WorkspaceCategory, WorkspaceSettings
        from applications.workspace import TEMPLATES
        from .imap_service import _should_skip_message

        company = Company.objects.create(
            name="GitHub Filtre", email="github-filtre@test.com",
            workspace_profile="custom",
        )
        template = TEMPLATES["github"]
        WorkspaceSettings.objects.create(company=company, **template["settings"])
        for index, item in enumerate(template["categories"], start=1):
            WorkspaceCategory.objects.create(
                company=company,
                code=f"CUSTOM_{index}",
                label=item["label"],
                description=item["description"],
                color_key=item["color_key"],
                keywords=item["keywords"],
                sender_patterns=item["sender_patterns"],
                position=index,
            )

        github_mail = self._parsed(
            sender_email="notifications@github.com",
            subject="[repo] Pull request #42: fix filter",
            body_text="A new pull request was opened.",
            clean_text="A new pull request was opened.",
        )
        self.assertFalse(_should_skip_message(company, github_mail))

        unrelated = self._parsed(
            sender_email="bulten@magaza.com",
            subject="Hafta sonu indirimi",
            body_text="Kampanya başladı.",
            clean_text="Kampanya başladı.",
        )
        self.assertTrue(_should_skip_message(company, unrelated))

    def test_switching_template_changes_filter_immediately(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from accounts.models import Role
        from .imap_service import _should_skip_message

        User = get_user_model()
        company = Company.objects.create(
            name="Şablon Geçiş", email="sablon-gecis@test.com",
            workspace_profile="custom",
        )
        role = Role.objects.create(code="admin", name="Admin")
        user = User.objects.create_user(
            email="sablon-gecis-admin@test.com",
            password="GucluParola123!",
            company=company,
            role=role,
        )
        client = APIClient()
        client.force_authenticate(user)

        gaming = self._parsed(
            sender_email="iletisim@etkinlikcepte.com.tr",
            subject="test",
            body_text="oyunumuz geçici süreliğine ücretsiz test etmek için play store linkimize tıklayın",
            clean_text="oyunumuz geçici süreliğine ücretsiz test etmek için play store linkimize tıklayın",
        )
        applied = client.post("/api/workspace/templates/gaming/apply/")
        self.assertEqual(applied.status_code, 200, applied.content)
        self.assertFalse(_should_skip_message(company, gaming))

        applied = client.post("/api/workspace/templates/github/apply/")
        self.assertEqual(applied.status_code, 200, applied.content)
        self.assertTrue(_should_skip_message(company, gaming))
        github = self._parsed(
            sender_email="notifications@github.com",
            subject="[repo] Pull request #7",
            body_text="Pull request opened",
            clean_text="Pull request opened",
        )
        self.assertFalse(_should_skip_message(company, github))

    def test_custom_requires_attachment_when_configured(self):
        from applications.models import WorkspaceCategory, WorkspaceSettings
        from .imap_service import _should_skip_message

        company = Company.objects.create(
            name="Ek Filtre", email="ek-filtre@test.com",
            workspace_profile="custom",
        )
        WorkspaceSettings.objects.create(
            company=company, allowed_domains=[], blocked_patterns=[], require_attachment=True
        )
        WorkspaceCategory.objects.create(
            company=company,
            code="CUSTOM_1",
            label="Başvuru",
            description="Başvuru ve CV",
            color_key="frontend",
            keywords=["başvuru"],
            sender_patterns=[],
            position=1,
        )
        no_file = self._parsed(subject="Başvuru", body_text="Merhaba")
        self.assertTrue(_should_skip_message(company, no_file))
        with_file = self._parsed(
            subject="Başvuru",
            body_text="Merhaba",
            attachments=[{"filename": "cv.pdf", "content_type": "application/pdf", "data": b"%PDF"}],
        )
        self.assertFalse(_should_skip_message(company, with_file))

    def test_unconfigured_custom_workspace_skips_mailbox(self):
        from .imap_service import _should_skip_message

        company = Company.objects.create(
            name="Kurulumsuz Custom", email="bos-custom@test.com",
            workspace_profile="custom",
        )
        parsed = self._parsed(subject="Rastgele mail", body_text="Merhaba")
        self.assertTrue(_should_skip_message(company, parsed))
