from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Role
from companies.models import Company

from . import crypto
from .imap_service import ImapAuthenticationError, clean_text, parse_email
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


class ImapSettingsApiTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(name="A Şirketi", email="a@test.com")
        self.company_b = Company.objects.create(name="B Şirketi", email="b@test.com")
        self.role = Role.objects.create(code="user", name="User")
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

    def test_put_empty_password_keeps_existing(self):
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
        self.assertEqual(res.status_code, 200, res.content)
        config = ImapCompanyConfig.objects.get(company=self.company_a)
        self.assertEqual(config.host, "imap.yeni.com")
        self.assertEqual(crypto.decrypt(config.password_encrypted), "gizli-sifre")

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
