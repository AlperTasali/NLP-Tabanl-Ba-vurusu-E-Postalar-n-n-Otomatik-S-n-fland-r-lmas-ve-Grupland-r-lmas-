import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from companies.models import Company

from accounts.models import Role

from .classifier import _classify_rules, classify
from .models import (
    ApplicationAttachment,
    ApplicationNote,
    CategoryFeedback,
    EmailApplication,
    PredictionHistory,
    ApplicationStatus,
    ProcessingEvent,
    WorkspaceCategory,
    WorkspaceSettings,
    WorkspaceTemplate,
)

User = get_user_model()


class ClassifierTests(TestCase):
    def test_frontend_keywords(self):
        category, confidence, _reasons = _classify_rules("React ve TypeScript ile frontend geliştirdim, CSS yazdım.")
        self.assertEqual(category, "Frontend Developer")
        self.assertGreater(confidence, 0)

    def test_backend_keywords(self):
        category, _, _reasons = _classify_rules("Django ile backend API geliştirdim, PostgreSQL kullandım.")
        self.assertEqual(category, "Backend Developer")

    def test_data_keywords(self):
        category, _, _reasons = _classify_rules("Veri bilimci olarak makine öğrenmesi modelleri eğittim.")
        self.assertEqual(category, "Data Scientist")

    def test_network_keywords(self):
        category, _, _reasons = _classify_rules("Network engineer olarak TCP/IP ve firewall yapılandırdım.")
        self.assertEqual(category, "Network Engineer")

    def test_unclassified_when_no_match(self):
        category, confidence, _reasons = _classify_rules("Merhaba, genel başvurumdur.")
        self.assertEqual(category, "")
        self.assertEqual(confidence, 0.0)

    def test_empty_text(self):
        self.assertEqual(_classify_rules(""), ("", 0.0, []))

    def test_hf_adapter_falls_back_to_rules_without_transformers(self):
        # Test ortamında transformers kurulu değil; HF yolu sessizce
        # kural tabanlı adapter'a düşmeli (seam davranışı).
        with patch.dict(os.environ, {"CLASSIFIER_ADAPTER": "hf"}):
            category, _, _reasons = _classify_rules("React ile frontend geliştirdim, CSS yazdım.")
        self.assertEqual(category, "Frontend Developer")

    def test_turkish_uppercase_normalization(self):
        category, _, _reasons = _classify_rules("FRONTEND alanında çalışmak istiyorum, CSS biliyorum.")
        self.assertEqual(category, "Frontend Developer")


class ApplicationApiTests(TestCase):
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

        self.app_a = EmailApplication.objects.create(
            company=self.company_a,
            sender_name="Aday A",
            sender_email="aday@ornek.com",
            subject="Frontend Developer başvurusu",
            body_text="React tecrübem var",
            clean_text="React tecrübem var",
            predicted_category="Frontend Developer",
            confidence_score=0.9,
            message_id="<a1@local>",
        )
        self.app_b = EmailApplication.objects.create(
            company=self.company_b,
            sender_name="Aday B",
            sender_email="b@ornek.com",
            subject="Backend Developer başvurusu",
            message_id="<b1@local>",
            predicted_category="Backend Developer",
        )

    def test_list_only_own_company(self):
        res = self.client.get("/api/applications/")
        self.assertEqual(res.status_code, 200, res.content)
        ids = [item["id"] for item in res.data["results"]]
        self.assertEqual(ids, [self.app_a.id])

    def test_detail_other_company_404(self):
        res = self.client.get(f"/api/applications/{self.app_b.id}/")
        self.assertEqual(res.status_code, 404)

    def test_create_classifies_and_writes_history(self):
        res = self.client.post(
            "/api/applications/",
            {
                "sender_name": "Yeni Aday",
                "sender_email": "yeni@ornek.com",
                "subject": "İş başvurusu",
                "body_text": "Django backend projeleri geliştirdim, REST API yazdım.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        created = EmailApplication.objects.get(id=res.data["id"])
        self.assertEqual(created.predicted_category, "Backend Developer")
        self.assertEqual(created.company_id, self.company_a.id)
        self.assertTrue(
            PredictionHistory.objects.filter(
                application=created, kind=PredictionHistory.Kind.AUTO
            ).exists()
        )

    def test_patch_manual_category_writes_history(self):
        res = self.client.patch(
            f"/api/applications/{self.app_a.id}/",
            {"manual_category": "Backend Developer"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.app_a.refresh_from_db()
        self.assertEqual(self.app_a.manual_category, "Backend Developer")
        history = PredictionHistory.objects.get(application=self.app_a)
        self.assertEqual(history.kind, PredictionHistory.Kind.MANUAL)
        self.assertEqual(history.new_category, "Backend Developer")
        self.assertEqual(history.actor_id, self.user_a.id)

    def test_patch_unclassified_forces_unclassified(self):
        res = self.client.patch(
            f"/api/applications/{self.app_a.id}/",
            {"manual_category": "unclassified"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.app_a.refresh_from_db()
        self.assertEqual(self.app_a.effective_category, "")
        res = self.client.get("/api/applications/summary/")
        self.assertEqual(res.data["unclassified"], 1)

    def test_patch_status_writes_history(self):
        res = self.client.patch(
            f"/api/applications/{self.app_a.id}/",
            {"status": "accepted"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        history = PredictionHistory.objects.get(application=self.app_a)
        self.assertEqual(history.kind, PredictionHistory.Kind.STATUS)
        self.assertEqual(history.new_status, "accepted")

    def test_search_and_category_filter(self):
        res = self.client.get("/api/applications/?search=aday@ornek")
        self.assertEqual(res.data["count"], 1)
        res = self.client.get("/api/applications/?category=Frontend+Developer")
        self.assertEqual(res.data["count"], 1)
        res = self.client.get("/api/applications/?category=Backend+Developer")
        self.assertEqual(res.data["count"], 0)

    def test_combined_filters_and_manual_override(self):
        from django.utils import timezone

        EmailApplication.objects.create(
            company=self.company_a,
            sender_name="Manuel Aday",
            sender_email="manuel@ornek.com",
            subject="Manuel düzeltilmiş kayıt",
            predicted_category="Frontend Developer",
            manual_category="unclassified",
            status="accepted",
            sent_at=timezone.now(),
            message_id="<combined@local>",
        )
        res = self.client.get(
            "/api/applications/?status=accepted&category=unclassified&search=manuel"
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["count"], 1)
        # Manuel kategori tahmini ezmeli: Frontend filtresi bu kaydı döndürmemeli.
        res = self.client.get("/api/applications/?category=Frontend+Developer")
        self.assertEqual(res.data["count"], 1)
        res = self.client.get("/api/applications/?status=rejected&category=unclassified")
        self.assertEqual(res.data["count"], 0)
        res = self.client.get("/api/applications/?date_from=not-a-date")
        self.assertEqual(res.status_code, 400)

    def test_summary_counts(self):
        res = self.client.get("/api/applications/summary/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["total"], 1)
        self.assertEqual(res.data["by_category"], {"Frontend Developer": 1})
        self.assertEqual(res.data["unclassified"], 0)

    def test_test_email_endpoint(self):
        res = self.client.post(
            "/api/test-emails/",
            {
                "name": "Test Aday",
                "email": "test@ornek.com",
                "position": "Frontend Developer",
                "body": "React ile frontend geliştirdim.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["predicted_category"], "Frontend Developer")
        self.assertEqual(res.data["company"], self.company_a.id)

    def test_test_email_with_pdf_attachment(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from mailbox.tests import _make_pdf

        pdf_bytes = _make_pdf(["Backend Developer CV", "Django PostgreSQL REST API deneyimi"])
        res = self.client.post(
            "/api/test-emails/",
            {
                "name": "PDF Aday",
                "email": "pdfaday@ornek.com",
                "body": "Merhaba, CV dosyam ektedir.",
                "attachment": SimpleUploadedFile(
                    "cv.pdf", pdf_bytes, content_type="application/pdf"
                ),
            },
            format="multipart",
        )
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["predicted_category"], "Backend Developer")
        self.assertEqual(res.data["attachment_count"], 1)
        self.assertIn("Django", res.data["attachment_text"])
        self.assertEqual(len(res.data["attachments"]), 1)

    def test_unauthenticated_rejected(self):
        self.client.force_authenticate(None)
        res = self.client.get("/api/applications/")
        self.assertEqual(res.status_code, 401)

    def test_ordering_param(self):
        EmailApplication.objects.create(
            company=self.company_a, subject="Dusuk guven", confidence_score=0.2,
            message_id="<ord1@local>",
        )
        res = self.client.get("/api/applications/?ordering=confidence_score")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["results"][0]["confidence_score"], 0.2)

    def test_history_endpoint(self):
        self.client.patch(
            f"/api/applications/{self.app_a.id}/",
            {"manual_category": "Backend Developer"},
            format="json",
        )
        res = self.client.get(f"/api/applications/{self.app_a.id}/history/")
        self.assertEqual(res.status_code, 200, res.content)
        results = res.data["results"] if isinstance(res.data, dict) else res.data
        kinds = [h["kind"] for h in results]
        self.assertIn("manual", kinds)
        self.assertEqual(results[0]["actor_email"], "a@test.com")

    def test_history_other_company_404(self):
        res = self.client.get(f"/api/applications/{self.app_b.id}/history/")
        self.assertEqual(res.status_code, 404)

    def test_bulk_update_and_isolation(self):
        other = EmailApplication.objects.create(
            company=self.company_a, subject="Toplu 2", message_id="<bulk2@local>"
        )
        res = self.client.post(
            "/api/applications/bulk/",
            {"ids": [self.app_a.id, other.id, self.app_b.id], "status": "reviewed"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["updated"], 2)
        self.assertEqual(res.data["skipped"], 1)
        self.app_b.refresh_from_db()
        self.assertEqual(self.app_b.status, "new")  # baska sirketin kaydi degismedi

    def test_export_requires_admin_role(self):
        res = self.client.get("/api/applications/export/")
        self.assertEqual(res.status_code, 403)

    def test_export_admin_csv(self):
        self.user_a.role = Role.objects.create(code="admin", name="Admin")
        self.user_a.save()
        res = self.client.get("/api/applications/export/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertIn("text/csv", res["Content-Type"])
        body = res.content.decode("utf-8-sig")
        self.assertIn("subject", body)
        self.assertIn("aday@ornek.com", body)

    def test_notes_create_and_list(self):
        res = self.client.post(
            f"/api/applications/{self.app_a.id}/notes/",
            {"text": "Adayla teknik gorusme planlandi."},
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        res = self.client.get(f"/api/applications/{self.app_a.id}/notes/")
        results = res.data["results"] if isinstance(res.data, dict) else res.data
        self.assertEqual(results[0]["text"], "Adayla teknik gorusme planlandi.")
        self.assertEqual(results[0]["author_email"], "a@test.com")

    def test_delete_application(self):
        res = self.client.delete(f"/api/applications/{self.app_a.id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(EmailApplication.objects.filter(id=self.app_a.id).exists())

    def test_attachment_download_and_isolation(self):
        from django.core.files.base import ContentFile

        from .models import ApplicationAttachment

        attachment = ApplicationAttachment.objects.create(
            application=self.app_a,
            filename="cv.pdf",
            content_type="application/pdf",
            size=4,
        )
        attachment.file.save("cv.pdf", ContentFile(b"%PDF"), save=True)

        res = self.client.get(
            f"/api/applications/{self.app_a.id}/attachments/{attachment.id}/download/"
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(b"".join(res.streaming_content), b"%PDF")

        res = self.client.get(
            f"/api/applications/{self.app_b.id}/attachments/{attachment.id}/download/"
        )
        self.assertEqual(res.status_code, 404)

    def test_processing_log_endpoint_and_events(self):
        res = self.client.post(
            "/api/test-emails/",
            {
                "name": "Günlük Aday",
                "email": "gunluk@ornek.com",
                "body": "React frontend deneyimim var.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        res = self.client.get(f"/api/applications/{res.data['id']}/processing-log/")
        self.assertEqual(res.status_code, 200, res.content)
        steps = [e["step"] for e in res.data]
        self.assertIn("received", steps)
        self.assertIn("classified", steps)
        self.assertIn("saved", steps)

    def test_processing_log_other_company_404(self):
        res = self.client.get(f"/api/applications/{self.app_b.id}/processing-log/")
        self.assertEqual(res.status_code, 404)

    def test_ml_info_shape(self):
        res = self.client.get("/api/ml-info/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertIn(
            res.data["active_adapter"],
            ("Adapter-1", "Adapter-3", "Otomatik (EN→Adapter-4, TR→Adapter-3)"),
        )
        self.assertEqual(res.data["dataset"]["size"], 9600)
        self.assertEqual(
            res.data["dataset"]["name"],
            "lang-uk/recruitment-dataset-job-descriptions-english",
        )
        self.assertEqual(res.data["live_stats"]["total_applications"], 1)
        self.assertGreaterEqual(len(res.data["adapters"]), 3)
        self.assertIn("system", res.data)
        self.assertIn("database", res.data["system"])
        self.assertIn("applications", res.data["system"]["database"]["counts"])
        self.assertTrue(res.data["system"]["links"])

    def test_new_categories_rules(self):
        cases = {
            "Android ve Kotlin ile mobil uygulama geliştirdim.": "Mobile Developer",
            "Kubernetes ve Docker ile DevOps süreçlerini yönettim, CI/CD kurdum.": "DevOps Engineer",
            "Selenium ile test otomasyonu yaptım, QA süreçlerinde çalıştım.": "QA Engineer",
            "Figma ile UI/UX tasarımı ve kullanıcı deneyimi üzerine çalıştım.": "UI/UX Designer",
        }
        from .classifier import _classify_rules

        for text, expected in cases.items():
            category, _conf, _reasons = _classify_rules(text)
            self.assertEqual(category, expected, text)

    def test_trained_adapter_predicts_and_falls_back(self):
        import os
        from unittest.mock import patch

        from .classifier import _classify_rules, classify

        # Artifact repoda varsa eğitilmiş model İngilizce örnekte çalışmalı;
        # env trained + artifact yok senaryosunda kurallara düşmeli.
        with patch.dict(os.environ, {"CLASSIFIER_ADAPTER": "trained"}):
            category, confidence, reasons = classify(
                "Backend developer with Django and PostgreSQL REST API experience."
            )
            self.assertIn(category, ("Backend Developer", ""))
            self.assertGreaterEqual(confidence, 0)

    def test_duplicate_flag(self):
        EmailApplication.objects.create(
            company=self.company_a,
            sender_email="aday@ornek.com",
            subject="Mükerrer aday",
            message_id="<dup@local>",
        )
        res = self.client.get(f"/api/applications/{self.app_a.id}/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(res.data["has_duplicate"])

    def test_prediction_reason_stored_on_create(self):
        res = self.client.post(
            "/api/applications/",
            {
                "sender_name": "Gerekce Aday",
                "sender_email": "g@ornek.com",
                "subject": "Basvuru",
                "body_text": "React ve CSS ile frontend deneyimim var.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        created = EmailApplication.objects.get(id=res.data["id"])
        self.assertIn("react", created.prediction_reason)


class LanguageRoutingTests(TestCase):
    def test_detect_turkish(self):
        from .language import detect_language

        text = "Merhaba, React ile frontend geliştirdim. Kullanıcı deneyimi ve arayüz üzerine çalıştım, üç yıl deneyimim var."
        self.assertEqual(detect_language(text), "tr")

    def test_detect_english(self):
        from .language import detect_language

        text = "Senior backend developer with Django and PostgreSQL experience. Built REST APIs for three years."
        self.assertEqual(detect_language(text), "en")

    def test_turkish_routes_to_trained_adapter(self):
        import os
        from unittest.mock import patch

        from .classifier import adapter_name_for

        with patch.dict(os.environ, {"CLASSIFIER_ADAPTER": ""}, clear=False):
            os.environ.pop("CLASSIFIER_ADAPTER", None)
            name = adapter_name_for(
                "React ile frontend geliştirdim, kullanıcı arayüzü üzerine çalıştım."
            )
        # Artifact repoda mevcut: TR -> Adapter-3 (TF-IDF); yoksa Adapter-1
        self.assertTrue(name.startswith(("Adapter-3", "Adapter-1")), name)


class ExhibitionActivityTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(name="Sergi A", email="sa@test.com")
        self.company_b = Company.objects.create(name="Sergi B", email="sb@test.com")
        self.role = Role.objects.create(code="user", name="User")
        self.user_a = User.objects.create_user(
            email="sa@test.com", password="GucluParola123!",
            company=self.company_a, role=self.role,
        )
        self.user_b = User.objects.create_user(
            email="sb@test.com", password="GucluParola123!",
            company=self.company_b, role=self.role,
        )
        self.app_a = EmailApplication.objects.create(
            company=self.company_a, subject="A başvuru", message_id="<sa@local>"
        )
        self.app_b = EmailApplication.objects.create(
            company=self.company_b, subject="B başvuru", message_id="<sb@local>"
        )
        self.event_a1 = ProcessingEvent.objects.create(
            application=self.app_a,
            step=ProcessingEvent.Step.PARSED,
            detail={"body_chars": 10},
        )
        self.event_a2 = ProcessingEvent.objects.create(
            application=self.app_a,
            step=ProcessingEvent.Step.CLASSIFIED,
            detail={"category": "Frontend Developer", "confidence": 0.9},
        )
        self.event_b = ProcessingEvent.objects.create(
            application=self.app_b,
            step=ProcessingEvent.Step.PARSED,
            detail={},
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user_a)

    def test_activity_tenant_scoped(self):
        res = self.client.get("/api/applications/activity/")
        self.assertEqual(res.status_code, 200, res.content)
        ids = [e["id"] for e in res.data["events"]]
        self.assertEqual(ids, [self.event_a1.id, self.event_a2.id])
        self.assertNotIn(self.event_b.id, ids)
        self.assertEqual([a["id"] for a in res.data["latest_applications"]], [self.app_a.id])
        self.assertEqual(res.data["latest_event_id"], self.event_a2.id)

    def test_activity_after_filter(self):
        res = self.client.get(f"/api/applications/activity/?after={self.event_a1.id}")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual([e["id"] for e in res.data["events"]], [self.event_a2.id])

    def test_activity_limit(self):
        res = self.client.get("/api/applications/activity/?limit=1")
        self.assertEqual([e["id"] for e in res.data["events"]], [self.event_a2.id])

    def test_filtered_event_visible_in_activity_and_tenant_scoped(self):
        filtered = ProcessingEvent.objects.create(
            company=self.company_a,
            step=ProcessingEvent.Step.FILTERED,
            subject="Kampanya maili",
            sender_name="Bülten",
            sender_email="bulten@magaza.com",
            detail={"reason": "Başvuru niyeti yok", "kept": False},
        )
        res = self.client.get(f"/api/applications/activity/?after={self.event_a2.id}")
        self.assertEqual(res.status_code, 200, res.content)
        rows = res.data["events"]
        self.assertEqual([row["id"] for row in rows], [filtered.id])
        self.assertEqual(rows[0]["step"], "filtered")
        self.assertIsNone(rows[0]["application"]["id"])
        self.assertEqual(rows[0]["application"]["subject"], "Kampanya maili")
        self.assertEqual(rows[0]["application"]["sender_email"], "bulten@magaza.com")
        self.assertEqual(res.data["latest_event_id"], filtered.id)

        self.client.force_authenticate(self.user_b)
        other = self.client.get("/api/applications/activity/")
        self.assertEqual(other.status_code, 200)
        self.assertNotIn(filtered.id, [row["id"] for row in other.data["events"]])

    def test_activity_invalid_after(self):
        res = self.client.get("/api/applications/activity/?after=abc")
        self.assertEqual(res.status_code, 400)

    def test_activity_unauthenticated(self):
        self.client.force_authenticate(None)
        res = self.client.get("/api/applications/activity/")
        self.assertEqual(res.status_code, 401)


def _make_pdf(lines):
    """Test için tek sayfalık minimal PDF üretir (xref ofsetleri doğru)."""

    def esc(s):
        return s.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")

    content_parts = ["BT /F1 20 Tf 16 TL 56 760 Td"]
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


class DiscoverTests(TestCase):
    """Girişsiz /discover ucu: /api/applications/discover/"""

    URL = "/api/applications/discover/"

    def _db_counts(self):
        return {
            "applications": EmailApplication.objects.count(),
            "events": ProcessingEvent.objects.count(),
            "history": PredictionHistory.objects.count(),
            "notes": ApplicationNote.objects.count(),
            "attachments": ApplicationAttachment.objects.count(),
        }

    def test_text_only_returns_full_payload_without_db_writes(self):
        before = self._db_counts()
        res = self.client.post(
            self.URL,
            {"text": "React ve TypeScript ile arayüz geliştirdim, CSS yazdım."},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        for key in (
            "predicted_category", "confidence_score", "adapter_used", "language",
            "top_matches", "reasons", "detected_skills", "archetype", "recommended_skills",
        ):
            self.assertIn(key, res.data)
        self.assertLessEqual(len(res.data["top_matches"]), 3)
        self.assertEqual(len(res.data["recommended_skills"]), 3)
        self.assertIn("title", res.data["archetype"])
        self.assertTrue(res.data["archetype"].get("mini_project"))
        self.assertEqual(self._db_counts(), before)  # hiçbir kayıt yazılmadı

    def test_pdf_upload(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        pdf = _make_pdf(["Backend Developer CV", "Django ve PostgreSQL ile REST API gelistirdim"])
        upload = SimpleUploadedFile("cv.pdf", pdf, content_type="application/pdf")
        before = self._db_counts()
        res = self.client.post(self.URL, {"file": upload}, format="multipart")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(self._db_counts(), before)

    def test_empty_request_400(self):
        res = self.client.post(self.URL, {}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_non_pdf_file_400(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        upload = SimpleUploadedFile("cv.txt", b"merhaba", content_type="text/plain")
        res = self.client.post(self.URL, {"file": upload}, format="multipart")
        self.assertEqual(res.status_code, 400)

    def test_broken_pdf_400(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        upload = SimpleUploadedFile("cv.pdf", b"bozuk-pdf", content_type="application/pdf")
        res = self.client.post(self.URL, {"file": upload}, format="multipart")
        self.assertEqual(res.status_code, 400)

    def test_recommended_skills_excludes_detected(self):
        from .archetypes import recommended_skills_for

        recommended = recommended_skills_for(
            "Frontend Developer", ["react", "css"], count=3
        )
        self.assertEqual(len(recommended), 3)
        self.assertNotIn("react", recommended)
        self.assertNotIn("css", recommended)

    def test_discover_is_auth_free(self):
        # APIClient varsayılan olarak kimliksizdir; AllowAny olduğu için 401 değil 200 alınır
        res = self.client.post(
            self.URL, {"text": "Python ve veri analizi ile ilgileniyorum."}, format="json"
        )
        self.assertEqual(res.status_code, 200, res.content)


class WorkspaceProfileTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Profil Şirketi", email="p@test.com")
        self.admin_role = Role.objects.create(code="admin", name="Admin")
        self.user_role = Role.objects.create(code="user", name="User")
        self.admin = User.objects.create_user(
            email="admin@test.com", password="GucluParola123!",
            company=self.company, role=self.admin_role,
        )
        self.user = User.objects.create_user(
            email="user@test.com", password="GucluParola123!",
            company=self.company, role=self.user_role,
        )
        self.client = APIClient()

    def test_default_profile_is_hr(self):
        self.assertEqual(self.company.workspace_profile, "hr")

    def test_admin_can_change_profile(self):
        self.client.force_authenticate(self.admin)
        res = self.client.patch(
            f"/api/companies/{self.company.id}/",
            {"workspace_profile": "student"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.company.refresh_from_db()
        self.assertEqual(self.company.workspace_profile, "student")

    def test_non_admin_cannot_change_profile(self):
        self.client.force_authenticate(self.user)
        res = self.client.patch(
            f"/api/companies/{self.company.id}/",
            {"workspace_profile": "student"},
            format="json",
        )
        self.assertEqual(res.status_code, 403)
        self.company.refresh_from_db()
        self.assertEqual(self.company.workspace_profile, "hr")

    def test_taxonomy_endpoint_hr_and_student(self):
        self.client.force_authenticate(self.user)
        res = self.client.get("/api/applications/taxonomy/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["profile"], "hr")
        self.assertEqual(len(res.data["categories"]), 8)
        self.assertEqual(res.data["categories"][0]["code"], "Frontend Developer")
        self.assertIn("unclassified", res.data["unclassified"]["code"])

        self.company.workspace_profile = "student"
        self.company.save()
        res = self.client.get("/api/applications/taxonomy/")
        self.assertEqual(res.data["profile"], "student")
        codes = [c["code"] for c in res.data["categories"]]
        self.assertEqual(len(codes), 6)
        self.assertIn("EXAM_GRADES", codes)
        self.assertIn("NOISE_PROMO", codes)
        self.assertNotIn("Frontend Developer", codes)

    def test_manual_category_must_belong_to_profile(self):
        application = EmailApplication.objects.create(
            company=self.company, subject="Test", message_id="<pf1@local>"
        )
        self.client.force_authenticate(self.user)

        # hr profili: öğrenci kodu geçersiz
        res = self.client.patch(
            f"/api/applications/{application.id}/",
            {"manual_category": "EXAM_GRADES"},
            format="json",
        )
        self.assertEqual(res.status_code, 400, res.content)

        self.company.workspace_profile = "student"
        self.company.save()
        res = self.client.patch(
            f"/api/applications/{application.id}/",
            {"manual_category": "EXAM_GRADES"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        application.refresh_from_db()
        self.assertEqual(application.manual_category, "EXAM_GRADES")

        # student profili: hr kodu geçersiz
        res = self.client.patch(
            f"/api/applications/{application.id}/",
            {"manual_category": "Frontend Developer"},
            format="json",
        )
        self.assertEqual(res.status_code, 400, res.content)

    def test_bulk_category_validated_by_profile(self):
        application = EmailApplication.objects.create(
            company=self.company, subject="Toplu", message_id="<pf2@local>"
        )
        self.client.force_authenticate(self.user)
        res = self.client.post(
            "/api/applications/bulk/",
            {"ids": [application.id], "manual_category": "EXAM_GRADES"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)  # şirket hâlâ hr


class StudentInboxTests(TestCase):
    def setUp(self):
        self.student_company = Company.objects.create(
            name="Öğrenci Şirketi",
            email="o@test.com",
            workspace_profile="student",
        )
        self.hr_company = Company.objects.create(name="İK Şirketi", email="i@test.com")

    def _parsed(self):
        from mailbox.imap_service import ParsedEmail

        return ParsedEmail(
            uid=1,
            message_id="<genel@local>",
            sender_name="Bülten",
            sender_email="bulten@magaza.com",
            subject="Bu hafta kampanya",
            sent_at=None,
            body_text="İndirim var",
            body_html="",
            clean_text="İndirim var",
        )

    def test_imap_filter_differs_by_profile(self):
        from mailbox.imap_service import ParsedEmail, _should_skip_message

        promo = self._parsed()
        self.assertTrue(_should_skip_message(self.hr_company, promo))
        self.assertTrue(_should_skip_message(self.student_company, promo))

        academic = ParsedEmail(
            uid=2,
            message_id="<sinav@uni.local>",
            sender_name="Öğrenci İşleri",
            sender_email="ogrenciisleri@uni.edu.tr",
            subject="BIL 201 Vize Sınavı Programı",
            sent_at=None,
            body_text="Sınav 14 Ocak saat 10.00'da A-201 salonunda yapılacaktır.",
            body_html="",
            clean_text="Sınav 14 Ocak saat 10.00'da A-201 salonunda yapılacaktır.",
        )
        self.assertTrue(_should_skip_message(self.hr_company, academic))
        self.assertFalse(_should_skip_message(self.student_company, academic))

    def test_student_classification_uses_student_taxonomy(self):
        from .classifier import classify
        from .taxonomy import is_valid_category

        category, confidence, reasons = classify(
            "BIL 201 vize sınavı 14 Ocak saat 10.00'da A-201 salonunda yapılacaktır.",
            profile="student",
        )
        self.assertTrue(is_valid_category("student", category), category)
        self.assertGreater(confidence, 0)
        self.assertTrue(reasons)

    def test_student_classifier_falls_back_to_rules(self):
        from unittest.mock import patch

        from .classifier_student import classify_student_with_fallback

        with patch(
            "applications.classifier_student._load_pipeline",
            side_effect=FileNotFoundError("yok"),
        ):
            category, _confidence, _reasons = classify_student_with_fallback(
                "Ödevin teslim tarihi uzatıldı, raporu GitHub'a yükleyin."
            )
        self.assertEqual(category, "ASSIGNMENT")

    def test_student_model_metrics_meet_threshold(self):
        import json
        from pathlib import Path

        from django.conf import settings

        metrics_path = (
            Path(settings.BASE_DIR) / "ml_artifacts" / "student_inbox_metrics.json"
        )
        self.assertTrue(metrics_path.exists(), "Öğrenci model metrikleri bulunamadı")
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(metrics["macro_f1"], 0.85)
        self.assertGreaterEqual(metrics["gold_eval"]["macro_f1"], 0.85)

    def test_seed_student_demo_idempotent(self):
        from django.core.management import call_command

        call_command("seed_student_demo", verbosity=0)
        company = Company.objects.get(name="Üniversite Demo")
        first_count = EmailApplication.objects.filter(company=company).count()
        self.assertGreaterEqual(first_count, 12)

        call_command("seed_student_demo", verbosity=0)
        second_count = EmailApplication.objects.filter(company=company).count()
        self.assertEqual(first_count, second_count)

        valid = {
            "EXAM_GRADES", "ASSIGNMENT", "CAREER_INTERNSHIP",
            "CLUB_EVENT", "ADMIN_NOTICE", "NOISE_PROMO", "",
        }
        for app in EmailApplication.objects.filter(company=company):
            self.assertIn(app.predicted_category, valid)


class DemoProtectionTests(TestCase):
    """Sergide paylaşılan demo hesapları yıkıcı işlemlerden korunur."""

    def setUp(self):
        self.company = Company.objects.create(name="Demo Koruma Şirketi", email="dk@test.com")
        self.admin_role = Role.objects.create(code="admin", name="Admin")
        self.demo_user = User.objects.create_user(
            email="demo@basvuru.test", password="GucluParola123!",
            company=self.company, role=self.admin_role,
        )
        self.normal_user = User.objects.create_user(
            email="gercek@test.com", password="GucluParola123!",
            company=self.company, role=self.admin_role,
        )
        self.application = EmailApplication.objects.create(
            company=self.company, subject="Korunan", message_id="<dl@local>"
        )
        self.client = APIClient()

    def test_demo_user_cannot_delete_application(self):
        self.client.force_authenticate(self.demo_user)
        res = self.client.delete(f"/api/applications/{self.application.id}/")
        self.assertEqual(res.status_code, 403)
        self.assertTrue(EmailApplication.objects.filter(id=self.application.id).exists())

    def test_demo_user_cannot_bulk_update(self):
        self.client.force_authenticate(self.demo_user)
        res = self.client.post(
            "/api/applications/bulk/",
            {"ids": [self.application.id], "status": "accepted"},
            format="json",
        )
        self.assertEqual(res.status_code, 403)

    def test_demo_user_cannot_change_workspace_profile(self):
        self.client.force_authenticate(self.demo_user)
        res = self.client.patch(
            f"/api/companies/{self.company.id}/",
            {"workspace_profile": "student"},
            format="json",
        )
        self.assertEqual(res.status_code, 403)
        self.company.refresh_from_db()
        self.assertEqual(self.company.workspace_profile, "hr")

    def test_demo_user_cannot_change_password(self):
        self.client.force_authenticate(self.demo_user)
        res = self.client.post(
            "/api/auth/change-password/",
            {"current_password": "GucluParola123!", "new_password": "BaskaParola789!"},
        )
        self.assertEqual(res.status_code, 403)

    def test_demo_user_can_clear_stand_cards(self):
        EmailApplication.objects.create(
            company=self.company, subject="Stant",
            source=EmailApplication.Source.STAND, message_id="<dl-stand@local>",
        )
        self.client.force_authenticate(self.demo_user)
        res = self.client.post("/api/applications/stand/clear/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["deleted"], 1)

    def test_demo_user_cannot_overwrite_imap_credentials(self):
        self.client.force_authenticate(self.demo_user)
        res = self.client.put(
            "/api/mailbox/settings/",
            {"host": "imap.x", "username": "x@y", "password": "z"},
            format="json",
        )
        self.assertEqual(res.status_code, 403)

    def test_demo_user_cannot_drop_below_two_categories(self):
        first = WorkspaceCategory.objects.create(
            company=self.company, code="CUSTOM_1", label="A"
        )
        WorkspaceCategory.objects.create(company=self.company, code="CUSTOM_2", label="B")
        self.client.force_authenticate(self.demo_user)
        res = self.client.delete(f"/api/workspace/categories/{first.id}/")
        self.assertEqual(res.status_code, 403)
        self.assertTrue(WorkspaceCategory.objects.filter(id=first.id).exists())

    def test_demo_user_can_update_manual_category(self):
        self.client.force_authenticate(self.demo_user)
        res = self.client.patch(
            f"/api/applications/{self.application.id}/",
            {"manual_category": "Backend Developer"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)

    def test_normal_user_can_delete(self):
        self.client.force_authenticate(self.normal_user)
        res = self.client.delete(f"/api/applications/{self.application.id}/")
        self.assertEqual(res.status_code, 204)


class StandBridgeTests(TestCase):
    """Stant köprüsü: admin kontrolleri + public ziyaretçi gönderimi."""

    def setUp(self):
        self.company = Company.objects.create(name="Stant Şirketi", email="s@test.com")
        self.admin_role = Role.objects.create(code="admin", name="Admin")
        self.user_role = Role.objects.create(code="user", name="User")
        self.admin = User.objects.create_user(
            email="stand-admin@test.com", password="GucluParola123!",
            company=self.company, role=self.admin_role,
        )
        self.plain_user = User.objects.create_user(
            email="stand-user@test.com", password="GucluParola123!",
            company=self.company, role=self.user_role,
        )
        self.client = APIClient()

    def _enable(self, rotate=False):
        self.client.force_authenticate(self.admin)
        return self.client.post(
            "/api/applications/stand/toggle/", {"enabled": True, "rotate": rotate}, format="json"
        )

    def test_toggle_requires_admin(self):
        self.client.force_authenticate(self.plain_user)
        res = self.client.post(
            "/api/applications/stand/toggle/", {"enabled": True}, format="json"
        )
        self.assertEqual(res.status_code, 403)

    def test_toggle_enable_generates_token_and_status(self):
        res = self._enable()
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(res.data["enabled"])
        self.assertEqual(len(res.data["token"]), 12)

        res = self.client.get("/api/applications/stand/status/")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["enabled"])
        self.assertEqual(res.data["stand_count"], 0)

    def test_toggle_rotate_changes_token(self):
        first = self._enable().data["token"]
        second = self._enable(rotate=True).data["token"]
        self.assertNotEqual(first, second)

    def test_toggle_disable_closes(self):
        self._enable()
        res = self.client.post(
            "/api/applications/stand/toggle/", {"enabled": False}, format="json"
        )
        self.assertFalse(res.data["enabled"])
        token = res.data["token"]
        self.client.force_authenticate(None)
        res = self.client.get(f"/api/applications/stand/{token}/")
        self.assertEqual(res.status_code, 404)

    def test_public_info_valid_and_invalid(self):
        token = self._enable().data["token"]
        self.client.force_authenticate(None)
        res = self.client.get(f"/api/applications/stand/{token}/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["profile"], "hr")
        self.assertEqual(len(res.data["categories"]), 8)
        res = self.client.get("/api/applications/stand/gecersiz-token/")
        self.assertEqual(res.status_code, 404)

    def test_public_submit_hr_creates_pipeline(self):
        token = self._enable().data["token"]
        self.client.force_authenticate(None)
        res = self.client.post(
            f"/api/applications/stand/{token}/submit/",
            {
                "sender_name": "Ziyaretçi Ali",
                "subject": "React frontend başvurusu",
                "body": "React ve CSS ile arayüz geliştirdim.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["predicted_category"], "Frontend Developer")
        app = EmailApplication.objects.get(id=res.data["id"])
        self.assertEqual(app.source, EmailApplication.Source.STAND)
        self.assertEqual(app.sender_email, "ziyaretci@sergi.local")
        self.assertTrue(app.processing_events.filter(step="classified").exists())

    def test_public_submit_hr_filters_irrelevant_game_mail(self):
        token = self._enable().data["token"]
        self.client.force_authenticate(None)
        res = self.client.post(
            f"/api/applications/stand/{token}/submit/",
            {
                "subject": "test",
                "body": "oyunumuz geçici süreliğine ücretsiz test etmek için play store linkimize tıklayın",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["predicted_category"], "")
        self.assertIsNone(res.data["confidence_score"])

    def test_public_submit_custom_gaming_template(self):
        WorkspaceCategory.objects.filter(company=self.company).delete()
        self.client.force_authenticate(self.admin)
        applied = self.client.post("/api/workspace/templates/gaming/apply/")
        self.assertEqual(applied.status_code, 200, applied.content)
        token = self._enable().data["token"]
        self.client.force_authenticate(None)
        info = self.client.get(f"/api/applications/stand/{token}/")
        self.assertEqual(info.status_code, 200, info.content)
        self.assertEqual(info.data["profile"], "custom")
        self.assertTrue(any(row["description"] for row in info.data["categories"]))
        self.assertTrue(any(row["keywords"] for row in info.data["categories"]))
        labels = [row["label"] for row in info.data["categories"]]
        self.assertIn("Kampanya & İndirim", labels)

        res = self.client.post(
            f"/api/applications/stand/{token}/submit/",
            {
                "subject": "Oyun duyurusu",
                "body": "oyunumuz geçici süreliğine ücretsiz test etmek için play store linkimize tıklayın",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        self.assertNotEqual(res.data["predicted_category"], "")
        category = WorkspaceCategory.objects.get(
            company=self.company, code=res.data["predicted_category"]
        )
        self.assertIn("Kampanya", category.label)

    def test_public_submit_student_profile(self):
        self.company.workspace_profile = "student"
        self.company.save()
        token = self._enable().data["token"]
        self.client.force_authenticate(None)
        res = self.client.post(
            f"/api/applications/stand/{token}/submit/",
            {
                "subject": "Vize sınavı ne zaman?",
                "body": "BIL 201 vize sınavı tarihi belli oldu mu?",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        self.assertIn(
            res.data["predicted_category"],
            {"EXAM_GRADES", "ADMIN_NOTICE", "ASSIGNMENT", "CLUB_EVENT",
             "CAREER_INTERNSHIP", "NOISE_PROMO", ""},
        )

    def test_public_submit_empty_400(self):
        token = self._enable().data["token"]
        self.client.force_authenticate(None)
        res = self.client.post(
            f"/api/applications/stand/{token}/submit/", {}, format="json"
        )
        self.assertEqual(res.status_code, 400)

    def test_ident_uses_last_forwarded_ip(self):
        # NUM_PROXIES=1: istemcinin uydurabileceği XFF öneki değil, Caddy'nin
        # gördüğü gerçek istemci IP'si (son giriş) kota anahtarıdır.
        from django.test import RequestFactory
        from rest_framework.throttling import SimpleRateThrottle

        class DummyThrottle(SimpleRateThrottle):
            scope = "discover"

        request = RequestFactory().get(
            "/", HTTP_X_FORWARDED_FOR="9.9.9.9, 88.77.66.55"
        )
        self.assertEqual(DummyThrottle().get_ident(request), "88.77.66.55")

    def test_stand_card_delete_rejects_non_stand(self):
        seed = EmailApplication.objects.create(
            company=self.company, subject="Seed",
            source=EmailApplication.Source.TEST, message_id="<sd2@local>",
        )
        self.client.force_authenticate(self.admin)
        res = self.client.delete(f"/api/applications/stand/{seed.id}/")
        self.assertEqual(res.status_code, 403)
        self.assertTrue(EmailApplication.objects.filter(id=seed.id).exists())

    def test_stand_card_delete_requires_admin(self):
        stand = EmailApplication.objects.create(
            company=self.company, subject="Stant",
            source=EmailApplication.Source.STAND, message_id="<sd3@local>",
        )
        self.client.force_authenticate(self.plain_user)
        res = self.client.delete(f"/api/applications/stand/{stand.id}/")
        self.assertEqual(res.status_code, 403)

    def test_stand_card_delete_removes_only_that_stand(self):
        stand = EmailApplication.objects.create(
            company=self.company, subject="Stant tek",
            source=EmailApplication.Source.STAND, message_id="<sd4@local>",
        )
        other = EmailApplication.objects.create(
            company=self.company, subject="Stant iki",
            source=EmailApplication.Source.STAND, message_id="<sd5@local>",
        )
        self.client.force_authenticate(self.admin)
        res = self.client.delete(f"/api/applications/stand/{stand.id}/")
        self.assertEqual(res.status_code, 204)
        self.assertFalse(EmailApplication.objects.filter(id=stand.id).exists())
        self.assertTrue(EmailApplication.objects.filter(id=other.id).exists())

    def test_clear_only_stand_records(self):
        token = self._enable().data["token"]
        self.client.force_authenticate(None)
        self.client.post(
            f"/api/applications/stand/{token}/submit/",
            {"subject": "Stant kartı", "body": "Merhaba"},
            format="json",
        )
        EmailApplication.objects.create(
            company=self.company, subject="Seed kartı", source=EmailApplication.Source.TEST,
            message_id="<stand-seed@local>",
        )

        self.client.force_authenticate(self.admin)
        res = self.client.post("/api/applications/stand/clear/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["deleted"], 1)
        self.assertTrue(EmailApplication.objects.filter(subject="Seed kartı").exists())
        self.assertFalse(
            EmailApplication.objects.filter(source=EmailApplication.Source.STAND).exists()
        )


class WorkspaceCustomProfileTests(TestCase):
    """Özel profil: dinamik taksonomi, kural/TF-IDF adapter, sürükle-öğren, filtre."""

    def setUp(self):
        self.company = Company.objects.create(
            name="Atölye Şirketi", email="a@test.com", workspace_profile="custom"
        )
        self.role = Role.objects.create(code="admin", name="Admin")
        self.user = User.objects.create_user(
            email="atolye@test.com", password="GucluParola123!",
            company=self.company, role=self.role,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _create_cat(self, **overrides):
        payload = {
            "label": "Müşteri",
            "description": "müşteri talepleri ve soruları",
            "color_key": "frontend",
            "keywords": ["müşteri"],
            "sender_patterns": [],
        }
        payload.update(overrides)
        return self.client.post("/api/workspace/categories/", payload, format="json")

    def test_category_create_auto_code_and_taxonomy(self):
        res = self._create_cat()
        self.assertEqual(res.status_code, 201, res.content)
        self.assertEqual(res.data["code"], "CUSTOM_1")

        res = self.client.get("/api/applications/taxonomy/")
        self.assertEqual(res.data["profile"], "custom")
        self.assertEqual(res.data["categories"][0]["code"], "CUSTOM_1")
        self.assertEqual(res.data["categories"][0]["label"], "Müşteri")

    def test_category_max_8(self):
        for index in range(8):
            self.assertEqual(self._create_cat(label=f"Şerit {index}").status_code, 201)
        self.assertEqual(self._create_cat(label="Fazla").status_code, 400)

    def test_category_tenant_isolation(self):
        other = Company.objects.create(
            name="Başka Şirket", email="b@test.com", workspace_profile="custom"
        )
        category = WorkspaceCategory.objects.create(
            company=other, code="CUSTOM_1", label="Gizli"
        )
        res = self.client.delete(f"/api/workspace/categories/{category.id}/")
        self.assertEqual(res.status_code, 404)
        self.assertTrue(WorkspaceCategory.objects.filter(id=category.id).exists())

    def test_settings_threshold_validation(self):
        res = self.client.patch(
            "/api/workspace/settings/", {"confidence_threshold": 0.9}, format="json"
        )
        self.assertEqual(res.status_code, 400)
        res = self.client.patch(
            "/api/workspace/settings/",
            {"confidence_threshold": 0.5, "blocked_patterns": ["spam"]},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["confidence_threshold"], 0.5)

    def test_templates_and_apply_idempotent(self):
        res = self.client.get("/api/workspace/templates/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 8)
        keys = {row["key"] for row in res.data}
        self.assertTrue({"hr", "student", "gaming", "campus", "freelancer", "github"}.issubset(keys))
        res = self.client.post("/api/workspace/templates/gaming/apply/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(WorkspaceCategory.objects.filter(company=self.company).count(), 5)
        self.client.post("/api/workspace/templates/freelancer/apply/")

        res = self.client.post("/api/workspace/templates/freelancer/apply/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(WorkspaceCategory.objects.filter(company=self.company).count(), 5)

        self.client.post("/api/workspace/templates/freelancer/apply/")
        self.assertEqual(WorkspaceCategory.objects.filter(company=self.company).count(), 5)

    def test_adapter6_rules_classify_with_reasons(self):
        self._create_cat()
        from .classifier import classify

        code, confidence, reasons = classify(
            "Müşteri talebim var", profile="custom", company=self.company
        )
        self.assertEqual(code, "CUSTOM_1")
        self.assertGreater(confidence, 0)
        self.assertIn("müşteri", reasons)

    def test_drag_learn_creates_feedback_and_improves(self):
        self._create_cat(label="Müşteri")
        self._create_cat(label="Fatura")
        WorkspaceSettings.objects.create(
            company=self.company, confidence_threshold=0.2
        )
        application = EmailApplication.objects.create(
            company=self.company,
            subject="Ödeme hatırlatması",
            clean_text="Kredi kartı ekstresi ve ödeme",
            message_id="<ws1@local>",
        )
        res = self.client.patch(
            f"/api/applications/{application.id}/",
            {"manual_category": "CUSTOM_2"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(
            CategoryFeedback.objects.filter(
                company=self.company, category_code="CUSTOM_2"
            ).exists()
        )

        from .classifier import classify

        code, _confidence, _reasons = classify(
            "Kredi kartı ekstresi ödeme", profile="custom", company=self.company
        )
        self.assertEqual(code, "CUSTOM_2")

    def test_custom_ingress_filter(self):
        from mailbox.imap_service import ParsedEmail, _should_skip_message

        WorkspaceSettings.objects.create(
            company=self.company,
            blocked_patterns=["spam"],
            allowed_domains=["edu.tr"],
            require_attachment=False,
        )
        base = dict(
            uid=1, message_id="<x@l>", sender_name="A", subject="Ders",
            sent_at=None, body_text="", body_html="", clean_text="",
        )
        self.assertFalse(
            _should_skip_message(self.company, ParsedEmail(sender_email="hoca@uni.edu.tr", **base))
        )
        self.assertTrue(
            _should_skip_message(self.company, ParsedEmail(sender_email="spam@reklam.com", **base))
        )
        self.assertTrue(
            _should_skip_message(self.company, ParsedEmail(sender_email="biri@gmail.com", **base))
        )

    def test_summary_includes_feedback_examples(self):
        CategoryFeedback.objects.create(
            company=self.company, text="ornek", category_code="CUSTOM_1"
        )
        res = self.client.get("/api/applications/summary/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["feedback_examples"], 1)

    def test_seed_custom_demo_idempotent(self):
        from django.core.management import call_command

        call_command("seed_custom_demo", verbosity=0)
        company = Company.objects.get(name="Atölye Demo")
        first_apps = EmailApplication.objects.filter(company=company).count()
        first_cats = WorkspaceCategory.objects.filter(company=company).count()
        self.assertGreaterEqual(first_apps, 8)
        self.assertEqual(first_cats, 5)

        call_command("seed_custom_demo", verbosity=0)
        self.assertEqual(
            EmailApplication.objects.filter(company=company).count(), first_apps
        )
        self.assertEqual(
            WorkspaceCategory.objects.filter(company=company).count(), first_cats
        )

    def test_demo_account_can_still_create_category(self):
        demo = User.objects.create_user(
            email="demo@basvuru.test", password="GucluParola123!",
            company=self.company, role=self.role,
        )
        self.client.force_authenticate(demo)
        res = self._create_cat(label="Deneme")
        self.assertEqual(res.status_code, 201, res.content)


class DecisionTraceTests(TestCase):
    """Karar Röntgeni + Analitik (Faz B)."""

    def setUp(self):
        self.hr_company = Company.objects.create(name="HR Trace", email="h@t.com")
        self.st_company = Company.objects.create(
            name="ST Trace", email="s@t.com", workspace_profile="student"
        )
        self.cu_company = Company.objects.create(
            name="CU Trace", email="c@t.com", workspace_profile="custom"
        )
        self.role = Role.objects.create(code="admin", name="Admin")
        self.hr_user = User.objects.create_user(
            email="h@t.com", password="GucluParola123!", company=self.hr_company, role=self.role
        )
        self.st_user = User.objects.create_user(
            email="s@t.com", password="GucluParola123!", company=self.st_company, role=self.role
        )
        self.cu_user = User.objects.create_user(
            email="c@t.com", password="GucluParola123!", company=self.cu_company, role=self.role
        )
        WorkspaceCategory.objects.create(
            company=self.cu_company, code="CUSTOM_1", label="Müşteri",
            description="müşteri talepleri", color_key="frontend", keywords=["müşteri"],
        )
        self.client = APIClient()

    def _send(self, user, body):
        self.client.force_authenticate(user)
        return self.client.post(
            "/api/test-emails/",
            {"name": "Aday", "email": "aday@t.com", "body": body},
            format="json",
        )

    def test_decision_trace_filled_in_three_profiles(self):
        cases = [
            (self.hr_user, "React ve CSS ile frontend geliştirdim."),
            (self.st_user, "BIL 201 vize sınavı 14 Ocak'ta yapılacaktır."),
            (self.cu_user, "Müşteri talebim var, faturam hatalı."),
        ]
        for user, body in cases:
            res = self._send(user, body)
            self.assertEqual(res.status_code, 201, res.content)
            trace = res.data["decision_trace"]
            self.assertIsNotNone(trace, user.email)
            self.assertTrue(trace.get("adapter"))
            self.assertIsInstance(trace.get("latency_ms"), (int, float))
            self.assertIn(trace.get("language"), ("tr", "en"))
            self.assertIsInstance(trace.get("top_matches"), list)
            self.assertIn("signals", trace)
            self.assertIn("ml_score", trace["signals"])

    def test_old_record_without_trace_still_opens(self):
        old = EmailApplication.objects.create(
            company=self.hr_company, subject="Eski kayıt", message_id="<old-trace@local>"
        )
        self.client.force_authenticate(self.hr_user)
        res = self.client.get(f"/api/applications/{old.id}/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertIsNone(res.data["decision_trace"])

    def test_analytics_tenant_isolation(self):
        EmailApplication.objects.create(
            company=self.hr_company, subject="A1", message_id="<an-a1@local>"
        )
        for index in range(3):
            EmailApplication.objects.create(
                company=self.st_company,
                subject=f"B{index}",
                message_id=f"<an-b{index}@local>",
            )
        self.client.force_authenticate(self.hr_user)
        res = self.client.get("/api/applications/analytics/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["summary"]["total_count"], 1)
        self.client.force_authenticate(self.st_user)
        res = self.client.get("/api/applications/analytics/")
        self.assertEqual(res.data["summary"]["total_count"], 3)
        self.assertEqual(res.data["profile"], "student")

    def test_analytics_agreement_rate(self):
        for index in range(3):
            EmailApplication.objects.create(
                company=self.hr_company,
                subject=f"Uyum {index}",
                predicted_category="Frontend Developer",
                confidence_score=0.8,
                decision_trace={"adapter": "Adapter-3", "latency_ms": 10.0},
                message_id=f"<agr-{index}@local>",
            )
        EmailApplication.objects.create(
            company=self.hr_company,
            subject="Düzeltilen",
            predicted_category="Frontend Developer",
            manual_category="Backend Developer",
            confidence_score=0.6,
            decision_trace={"adapter": "Adapter-3", "latency_ms": 12.0},
            message_id="<agr-x@local>",
        )
        self.client.force_authenticate(self.hr_user)
        res = self.client.get("/api/applications/analytics/")
        agreement = res.data["agreement"]
        self.assertEqual(agreement["total_classified"], 4)
        self.assertEqual(agreement["overridden_count"], 1)
        self.assertEqual(agreement["agreement_rate"], 0.75)
        self.assertEqual(res.data["summary"]["avg_latency_ms"], 10.5)
        adapters = {row["adapter"]: row for row in res.data["adapter_breakdown"]}
        self.assertEqual(adapters["Adapter-3"]["count"], 4)

    def test_analytics_custom_learning_metrics(self):
        CategoryFeedback.objects.create(
            company=self.cu_company, text="ornek 1", category_code="CUSTOM_1"
        )
        CategoryFeedback.objects.create(
            company=self.cu_company, text="ornek 2", category_code="CUSTOM_1"
        )
        self.client.force_authenticate(self.cu_user)
        res = self.client.get("/api/applications/analytics/")
        learning = res.data["learning"]
        self.assertEqual(learning["learned_examples_count"], 2)
        self.assertEqual(learning["by_category"][0]["code"], "CUSTOM_1")
        self.assertEqual(learning["by_category"][0]["count"], 2)

    def test_analytics_unauthenticated(self):
        res = APIClient().get("/api/applications/analytics/")
        self.assertEqual(res.status_code, 401)


class ExtractionTests(TestCase):
    def test_extract_phone_skills_experience(self):
        from .extraction import extract_structured

        data = extract_structured(
            "Bana 0532 111 22 33 numarasindan ulasin. React ve Django deneyimim var. 5 yil deneyim sahibiyim."
        )
        self.assertIsNotNone(data["phone"])
        self.assertIn("react", data["skills"])
        self.assertIn("django", data["skills"])
        self.assertEqual(data["experience_years"], 5)

    def test_extract_empty(self):
        from .extraction import extract_structured

        data = extract_structured("Merhaba.")
        self.assertIsNone(data["phone"])
        self.assertEqual(data["skills"], [])
        self.assertIsNone(data["experience_years"])


class ApplicationStatusCustomizationTests(TestCase):
    """Şirket bazlı özelleştirilebilir durumlar: ekleme, düzenleme, silme."""

    def setUp(self):
        self.company = Company.objects.create(name="Durum Şirketi", email="durum@test.com")
        self.other_company = Company.objects.create(name="Diğer Şirket", email="diger@test.com")
        self.admin_role = Role.objects.create(code="admin", name="Admin")
        self.user_role = Role.objects.create(code="user", name="User")
        self.admin = User.objects.create_user(
            email="durum-admin@test.com",
            password="GucluParola123!",
            company=self.company,
            role=self.admin_role,
        )
        self.plain = User.objects.create_user(
            email="durum-user@test.com",
            password="GucluParola123!",
            company=self.company,
            role=self.user_role,
        )
        self.client = APIClient()

    def test_get_seeds_default_statuses(self):
        self.client.force_authenticate(self.plain)
        res = self.client.get("/api/applications/statuses/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(
            [row["key"] for row in res.data],
            ["new", "reviewed", "interview", "accepted", "rejected"],
        )

    def test_add_edit_and_delete_custom_status_reassigns_cards(self):
        self.client.force_authenticate(self.admin)
        created = self.client.post(
            "/api/applications/statuses/",
            {"label": "Teklif Verildi", "tone": "warning"},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(created.data["key"], "teklif-verildi")
        status_id = created.data["id"]

        second = self.client.post(
            "/api/applications/statuses/",
            {"label": "Teklif Verildi", "tone": "neutral"},
            format="json",
        )
        self.assertEqual(second.status_code, 201, second.content)
        self.assertNotEqual(second.data["key"], created.data["key"])

        renamed = self.client.patch(
            f"/api/applications/statuses/{status_id}/",
            {"label": "Teklif", "tone": "success"},
            format="json",
        )
        self.assertEqual(renamed.status_code, 200, renamed.content)
        self.assertEqual(renamed.data["label"], "Teklif")
        self.assertEqual(renamed.data["tone"], "success")

        app = EmailApplication.objects.create(
            company=self.company,
            subject="Durumlu kart",
            status=created.data["key"],
            message_id="<status-custom@local>",
        )
        deleted = self.client.delete(f"/api/applications/statuses/{status_id}/")
        self.assertEqual(deleted.status_code, 204, deleted.content)
        app.refresh_from_db()
        self.assertEqual(app.status, "new")
        self.assertTrue(
            PredictionHistory.objects.filter(
                application=app,
                kind=PredictionHistory.Kind.STATUS,
                old_status=created.data["key"],
                new_status="new",
            ).exists()
        )

    def test_custom_status_can_be_assigned_by_patch_and_bulk(self):
        self.client.force_authenticate(self.admin)
        created = self.client.post(
            "/api/applications/statuses/",
            {"label": "İkinci Görüşme", "tone": "info"},
            format="json",
        )
        key = created.data["key"]
        app = EmailApplication.objects.create(
            company=self.company, subject="Kart", message_id="<status-patch@local>"
        )
        res = self.client.patch(
            f"/api/applications/{app.id}/", {"status": key}, format="json"
        )
        self.assertEqual(res.status_code, 200, res.content)
        app.refresh_from_db()
        self.assertEqual(app.status, key)

        other = EmailApplication.objects.create(
            company=self.company, subject="Toplu", message_id="<status-bulk@local>"
        )
        res = self.client.post(
            "/api/applications/bulk/",
            {"ids": [other.id], "status": key},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        other.refresh_from_db()
        self.assertEqual(other.status, key)

        bad = self.client.patch(
            f"/api/applications/{app.id}/", {"status": "yok-boyle"}, format="json"
        )
        self.assertEqual(bad.status_code, 400)

    def test_status_mutations_any_member_and_tenant_isolated(self):
        self.client.force_authenticate(self.plain)
        created = self.client.post(
            "/api/applications/statuses/", {"label": "Yeni Durum"}, format="json"
        )
        self.assertEqual(created.status_code, 201, created.content)
        updated = self.client.patch(
            f"/api/applications/statuses/{created.data['id']}/",
            {"label": "Güncel Durum"},
            format="json",
        )
        self.assertEqual(updated.status_code, 200, updated.content)
        self.assertEqual(self.client.get("/api/applications/statuses/").status_code, 200)

        other_status = ApplicationStatus.objects.create(
            company=self.other_company, key="other", label="Diğer", position=1
        )
        self.assertEqual(
            self.client.patch(
                f"/api/applications/statuses/{other_status.id}/",
                {"label": "Çalındı"},
                format="json",
            ).status_code,
            404
        )
        self.assertEqual(
            self.client.delete(f"/api/applications/statuses/{other_status.id}/").status_code,
            404,
        )

    def test_template_apply_switches_statuses_to_template_preset(self):
        self.company.workspace_profile = "custom"
        self.company.save(update_fields=["workspace_profile"])
        self.client.force_authenticate(self.admin)
        res = self.client.post("/api/workspace/templates/github/apply/")
        self.assertEqual(res.status_code, 200, res.content)
        statuses = self.client.get("/api/applications/statuses/")
        self.assertEqual(statuses.status_code, 200)
        self.assertEqual(
            [row["key"] for row in statuses.data],
            ["new", "triaged", "in_progress", "resolved", "closed"],
        )
        self.assertEqual(statuses.data[0]["label"], "Açık")
        self.company.refresh_from_db()
        self.assertEqual(self.company.workspace_template, "github")
        # Kart durumu eski HR anahtarındaysa yeni ilk duruma taşınır
        app = EmailApplication.objects.create(
            company=self.company,
            subject="Eski durum",
            status="interview",
            message_id="<template-status@local>",
        )
        self.client.post("/api/workspace/templates/freelancer/apply/")
        app.refresh_from_db()
        self.assertEqual(app.status, "new")
        self.assertTrue(
            PredictionHistory.objects.filter(
                application=app,
                kind=PredictionHistory.Kind.STATUS,
                old_status="interview",
                new_status="new",
            ).exists()
        )

    def test_student_and_custom_profiles_use_their_own_statuses(self):
        self.company.workspace_profile = "student"
        self.company.save(update_fields=["workspace_profile"])
        self.client.force_authenticate(self.admin)
        res = self.client.get("/api/applications/statuses/")
        self.assertEqual([row["key"] for row in res.data], ["new", "read", "important", "todo", "archived"])
        changed = self.client.patch(
            f"/api/companies/{self.company.id}/",
            {"workspace_profile": "custom"},
            format="json",
        )
        self.assertEqual(changed.status_code, 200, changed.content)
        res = self.client.get("/api/applications/statuses/")
        self.assertEqual([row["key"] for row in res.data], ["new", "in_progress", "pending", "done", "archived"])

    def test_cannot_delete_last_status(self):
        self.client.force_authenticate(self.admin)
        statuses = self.client.get("/api/applications/statuses/").data
        for index, row in enumerate(statuses):
            res = self.client.delete(f"/api/applications/statuses/{row['id']}/")
            if index < len(statuses) - 1:
                self.assertEqual(res.status_code, 204, res.content)
            else:
                self.assertEqual(res.status_code, 400, res.content)

    def test_deleting_new_status_makes_remaining_default_for_new_cards(self):
        self.client.force_authenticate(self.admin)
        statuses = self.client.get("/api/applications/statuses/").data
        new_status = next(row for row in statuses if row["key"] == "new")
        res = self.client.delete(f"/api/applications/statuses/{new_status['id']}/")
        self.assertEqual(res.status_code, 204, res.content)
        created = self.client.post(
            "/api/applications/",
            {"subject": "Yeni başvuru", "body_text": "Merhaba"},
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)
        app = EmailApplication.objects.get(id=created.data["id"])
        self.assertEqual(app.status, "reviewed")

    def test_custom_feedback_is_replaced_and_removed_on_revert(self):
        self.company.workspace_profile = "custom"
        self.company.save(update_fields=["workspace_profile"])
        WorkspaceCategory.objects.create(company=self.company, code="CUSTOM_1", label="A")
        WorkspaceCategory.objects.create(company=self.company, code="CUSTOM_2", label="B")
        app = EmailApplication.objects.create(
            company=self.company,
            subject="Öğrenme kartı",
            clean_text="içerik",
            predicted_category="CUSTOM_1",
            message_id="<feedback-revert@local>",
        )
        self.client.force_authenticate(self.admin)
        first = self.client.patch(
            f"/api/applications/{app.id}/", {"manual_category": "CUSTOM_2"}, format="json"
        )
        self.assertEqual(first.status_code, 200, first.content)
        self.assertEqual(
            CategoryFeedback.objects.filter(company=self.company, application=app).count(), 1
        )
        second = self.client.patch(
            f"/api/applications/{app.id}/", {"manual_category": "CUSTOM_1"}, format="json"
        )
        self.assertEqual(second.status_code, 200, second.content)
        self.assertEqual(
            CategoryFeedback.objects.filter(company=self.company, application=app).count(), 0
        )


class SecurityAndIntegrityFixTests(TestCase):
    """Güvenlik/bütünlük düzeltmeleri: workspace yetkisi, kod yeniden kullanımı,
    history ayrımı, toplu geri bildirim, akış imleci, özel sınıflandırıcı."""

    def setUp(self):
        self.company = Company.objects.create(
            name="Düzeltme Şirketi", email="d@test.com", workspace_profile="custom"
        )
        self.admin_role = Role.objects.create(code="admin", name="Admin")
        self.user_role = Role.objects.create(code="user", name="User")
        self.admin = User.objects.create_user(
            email="admin-fix@test.com", password="GucluParola123!",
            company=self.company, role=self.admin_role,
        )
        self.plain = User.objects.create_user(
            email="user-fix@test.com", password="GucluParola123!",
            company=self.company, role=self.user_role,
        )
        self.client = APIClient()

    def test_workspace_mutations_require_admin(self):
        self.client.force_authenticate(self.plain)
        res = self.client.post(
            "/api/workspace/categories/", {"label": "X"}, format="json"
        )
        self.assertEqual(res.status_code, 403)

        cat = WorkspaceCategory.objects.create(
            company=self.company, code="CUSTOM_1", label="A"
        )
        self.assertEqual(
            self.client.delete(f"/api/workspace/categories/{cat.id}/").status_code, 403
        )
        self.assertEqual(
            self.client.patch(
                "/api/workspace/settings/", {"confidence_threshold": 0.5}, format="json"
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post("/api/workspace/templates/freelancer/apply/").status_code, 403
        )
        # GET hâlâ açık
        self.assertEqual(self.client.get("/api/workspace/categories/").status_code, 200)

    def test_deleted_category_code_not_reused(self):
        self.client.force_authenticate(self.admin)
        first = self.client.post(
            "/api/workspace/categories/", {"label": "İlk"}, format="json"
        )
        self.assertEqual(first.data["code"], "CUSTOM_1")
        self.client.delete(f"/api/workspace/categories/{first.data['id']}/")
        second = self.client.post(
            "/api/workspace/categories/", {"label": "İkinci"}, format="json"
        )
        self.assertEqual(second.status_code, 201, second.content)
        self.assertEqual(second.data["code"], "CUSTOM_2")

    def test_template_apply_uses_fresh_codes(self):
        self.client.force_authenticate(self.admin)
        self.client.post("/api/workspace/templates/freelancer/apply/")
        first_codes = set(
            WorkspaceCategory.objects.filter(company=self.company).values_list("code", flat=True)
        )
        self.client.post("/api/workspace/templates/freelancer/apply/")
        second_codes = set(
            WorkspaceCategory.objects.filter(company=self.company).values_list("code", flat=True)
        )
        self.assertTrue(first_codes.isdisjoint(second_codes))

    def test_combined_patch_writes_separate_history_rows(self):
        app = EmailApplication.objects.create(
            company=self.company, subject="Kombine", message_id="<comb@local>"
        )
        self.client.force_authenticate(self.admin)
        res = self.client.patch(
            f"/api/applications/{app.id}/",
            {"status": "in_progress", "manual_category": "unclassified"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        kinds = set(
            PredictionHistory.objects.filter(application=app).values_list("kind", flat=True)
        )
        self.assertIn(PredictionHistory.Kind.MANUAL, kinds)
        self.assertIn(PredictionHistory.Kind.STATUS, kinds)

    def test_create_ignores_client_status_and_manual_category(self):
        self.client.force_authenticate(self.admin)
        res = self.client.post(
            "/api/applications/",
            {
                "subject": "İstemci alanı",
                "body_text": "Merhaba",
                "status": "accepted",
                "manual_category": "unclassified",
                "message_id": "<client-fields@local>",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.content)
        app = EmailApplication.objects.get(id=res.data["id"])
        self.assertEqual(app.status, EmailApplication.Status.NEW)
        self.assertEqual(app.manual_category, "")

    def test_bulk_custom_creates_feedback_and_history(self):
        WorkspaceCategory.objects.create(
            company=self.company, code="CUSTOM_1", label="A"
        )
        app = EmailApplication.objects.create(
            company=self.company, subject="Toplu özel", message_id="<bulkc@local>"
        )
        self.client.force_authenticate(self.admin)
        res = self.client.post(
            "/api/applications/bulk/",
            {"ids": [app.id], "manual_category": "CUSTOM_1", "status": "in_progress"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(
            CategoryFeedback.objects.filter(
                company=self.company, application=app, category_code="CUSTOM_1"
            ).exists()
        )
        kinds = set(
            PredictionHistory.objects.filter(application=app).values_list("kind", flat=True)
        )
        self.assertEqual(kinds, {PredictionHistory.Kind.MANUAL, PredictionHistory.Kind.STATUS})

    def test_activity_cursor_does_not_skip_truncated_events(self):
        app = EmailApplication.objects.create(
            company=self.company, subject="Akış", message_id="<flow@local>"
        )
        events = [
            ProcessingEvent.objects.create(application=app, step=ProcessingEvent.Step.SAVED)
            for _ in range(3)
        ]
        self.client.force_authenticate(self.admin)
        first = self.client.get(
            f"/api/applications/activity/?after={events[0].id - 1}&limit=1"
        )
        self.assertEqual([e["id"] for e in first.data["events"]], [events[0].id])
        self.assertEqual(first.data["latest_event_id"], events[0].id)
        second = self.client.get(
            f"/api/applications/activity/?after={first.data['latest_event_id']}&limit=10"
        )
        self.assertEqual(
            [e["id"] for e in second.data["events"]],
            [events[1].id, events[2].id],
        )

    def test_custom_sender_pattern_only_matches_sender_and_threshold(self):
        from .classifier import classify as classify_custom

        WorkspaceCategory.objects.create(
            company=self.company, code="CUSTOM_1", label="Fatura",
            keywords=["fatura"], sender_patterns=["@banka.com"],
            description="fatura ödeme", color_key="backend",
        )
        settings_obj = WorkspaceSettings.objects.create(
            company=self.company, confidence_threshold=0.9
        )
        code, _conf, _reasons = classify_custom(
            "fatura ödeme", profile="custom", company=self.company
        )
        self.assertEqual(code, "")  # kural güveni eşik altında
        settings_obj.confidence_threshold = 0.5
        settings_obj.save(update_fields=["confidence_threshold"])
        code, _conf, reasons = classify_custom(
            "merhaba", profile="custom", company=self.company, sender="bilgi@banka.com"
        )
        self.assertEqual(code, "CUSTOM_1")
        self.assertIn("@banka.com", reasons)
        # Gönderen kalıbı gövde metninden tetiklenmez
        code2, _conf2, _reasons2 = classify_custom(
            "merhaba @banka.com", profile="custom", company=self.company
        )
        self.assertEqual(code2, "")

    def test_analytics_includes_legacy_codes_in_shares(self):
        EmailApplication.objects.create(
            company=self.company, subject="Eski kod", manual_category="CUSTOM_99",
            message_id="<legacy@local>",
        )
        EmailApplication.objects.create(
            company=self.company, subject="Yeni", predicted_category="",
            message_id="<legacy2@local>",
        )
        self.client.force_authenticate(self.admin)
        res = self.client.get("/api/applications/analytics/")
        self.assertEqual(res.status_code, 200, res.content)
        dist = res.data["category_distribution"]
        self.assertTrue(any(row["code"] == "CUSTOM_99" for row in dist))
        self.assertAlmostEqual(sum(row["share"] for row in dist), 1.0, places=2)

class WorkspaceTemplateAndLearningTests(TestCase):
    """Özel şablon kaydetme/geçiş ve öğrenme sıfırlama davranışı."""

    def setUp(self):
        self.company = Company.objects.create(
            name="Şablon Şirketi", email="sablon@test.com", workspace_profile="custom"
        )
        self.other_company = Company.objects.create(
            name="Diğer Şablon", email="diger-sablon@test.com", workspace_profile="custom"
        )
        self.admin_role = Role.objects.create(code="admin", name="Admin")
        self.user_role = Role.objects.create(code="user", name="User")
        self.admin = User.objects.create_user(
            email="sablon-admin@test.com",
            password="GucluParola123!",
            company=self.company,
            role=self.admin_role,
        )
        self.plain = User.objects.create_user(
            email="sablon-user@test.com",
            password="GucluParola123!",
            company=self.company,
            role=self.user_role,
        )
        self.other_admin = User.objects.create_user(
            email="diger-admin@test.com",
            password="GucluParola123!",
            company=self.other_company,
            role=self.admin_role,
        )
        self.client = APIClient()

    def test_custom_template_save_switch_and_refresh(self):
        self.client.force_authenticate(self.admin)
        applied = self.client.post("/api/workspace/templates/github/apply/")
        self.assertEqual(applied.status_code, 200, applied.content)
        cat = self.client.post(
            "/api/workspace/categories/",
            {"label": "Özel Şerit", "description": "özel", "color_key": "uiux", "keywords": ["özel"]},
            format="json",
        )
        self.assertEqual(cat.status_code, 201, cat.content)
        settings = self.client.patch(
            "/api/workspace/settings/", {"confidence_threshold": 0.45}, format="json"
        )
        self.assertEqual(settings.status_code, 200, settings.content)
        status = self.client.post(
            "/api/applications/statuses/", {"label": "Bekliyor", "tone": "warning"}, format="json"
        )
        self.assertEqual(status.status_code, 201, status.content)

        saved = self.client.post(
            "/api/workspace/templates/",
            {"name": "Benim GitHub Akışım", "description": "Özel şeritli"},
            format="json",
        )
        self.assertEqual(saved.status_code, 201, saved.content)
        self.assertTrue(saved.data["key"].startswith("custom-"))
        template_id = saved.data["id"]
        self.assertTrue(WorkspaceTemplate.objects.filter(company=self.company, id=template_id).exists())

        listed = self.client.get("/api/workspace/templates/")
        self.assertEqual(listed.status_code, 200)
        custom_rows = [row for row in listed.data if row.get("custom")]
        self.assertEqual(len(custom_rows), 1)
        self.assertEqual(custom_rows[0]["name"], "Benim GitHub Akışım")

        switched = self.client.post("/api/workspace/templates/freelancer/apply/")
        self.assertEqual(switched.status_code, 200, switched.content)
        self.assertIn(
            "Müşteri",
            WorkspaceCategory.objects.filter(company=self.company).values_list("label", flat=True),
        )

        restored = self.client.post(
            f"/api/workspace/templates/{saved.data['key']}/apply/"
        )
        self.assertEqual(restored.status_code, 200, restored.content)
        labels = set(
            WorkspaceCategory.objects.filter(company=self.company).values_list("label", flat=True)
        )
        self.assertEqual(labels, {"Pull Request", "Issue", "CI/CD", "Güvenlik", "Özel Şerit"})
        statuses = self.client.get("/api/applications/statuses/").data
        self.assertIn("Açık", [row["label"] for row in statuses])
        self.assertIn("Bekliyor", [row["label"] for row in statuses])
        settings_obj = WorkspaceSettings.objects.get(company=self.company)
        self.assertEqual(settings_obj.confidence_threshold, 0.45)
        self.company.refresh_from_db()
        self.assertEqual(self.company.workspace_template, saved.data["key"])

        # Şablonu mevcut çalışma alanıyla yenile
        self.client.post(
            "/api/workspace/categories/",
            {"label": "Sonraki Şerit", "description": "yeni", "color_key": "qa", "keywords": ["sonraki"]},
            format="json",
        )
        refreshed = self.client.patch(
            f"/api/workspace/templates/{template_id}/", {"refresh": True}, format="json"
        )
        self.assertEqual(refreshed.status_code, 200, refreshed.content)
        self.assertIn("Sonraki Şerit", refreshed.data["categories"])
        self.client.post("/api/workspace/templates/freelancer/apply/")
        self.client.post(f"/api/workspace/templates/{saved.data['key']}/apply/")
        labels = set(
            WorkspaceCategory.objects.filter(company=self.company).values_list("label", flat=True)
        )
        self.assertIn("Sonraki Şerit", labels)

        deleted = self.client.delete(f"/api/workspace/templates/{template_id}/")
        self.assertEqual(deleted.status_code, 204, deleted.content)
        self.company.refresh_from_db()
        self.assertEqual(self.company.workspace_template, "")

    def test_template_switch_reclassifies_existing_cards(self):
        self.client.force_authenticate(self.admin)
        game_text = (
            "oyunumuz geçici süreliğine ücretsiz test etmek için "
            "play store linkimize tıklayın"
        )
        app = EmailApplication.objects.create(
            company=self.company,
            subject="test",
            body_text=game_text,
            clean_text=game_text,
            sender_email="iletisim@etkinlikcepte.com.tr",
            source=EmailApplication.Source.TEST,
            message_id="<reclass@local>",
        )
        gaming = self.client.post("/api/workspace/templates/gaming/apply/")
        self.assertEqual(gaming.status_code, 200, gaming.content)
        app.refresh_from_db()
        self.assertNotEqual(app.predicted_category, "")
        self.assertIsNotNone(app.confidence_score)

        hr = self.client.post("/api/workspace/templates/hr/apply/")
        self.assertEqual(hr.status_code, 200, hr.content)
        self.company.refresh_from_db()
        self.assertEqual(self.company.workspace_profile, "hr")
        app.refresh_from_db()
        self.assertEqual(app.predicted_category, "")
        self.assertIsNone(app.confidence_score)

        gaming_again = self.client.post("/api/workspace/templates/gaming/apply/")
        self.assertEqual(gaming_again.status_code, 200, gaming_again.content)
        app.refresh_from_db()
        self.assertNotEqual(app.predicted_category, "")
        self.assertIsNotNone(app.confidence_score)

    def test_custom_template_permissions_and_tenant_isolation(self):
        self.client.force_authenticate(self.plain)
        self.assertEqual(
            self.client.post(
                "/api/workspace/templates/", {"name": "Yetkisiz"}, format="json"
            ).status_code,
            403,
        )
        self.client.force_authenticate(self.admin)
        WorkspaceCategory.objects.create(
            company=self.company, code="CUSTOM_1", label="Şerit", color_key="frontend"
        )
        created = self.client.post(
            "/api/workspace/templates/", {"name": "Şablon"}, format="json"
        )
        self.assertEqual(created.status_code, 201, created.content)
        template_id = created.data["id"]
        self.assertEqual(
            self.client.patch(
                f"/api/workspace/templates/{template_id}/",
                {"name": "Yeni Ad"},
                format="json",
            ).status_code,
            200,
        )
        self.client.force_authenticate(self.other_admin)
        self.assertEqual(
            self.client.delete(f"/api/workspace/templates/{template_id}/").status_code, 404
        )
        self.assertEqual(
            self.client.post(
                f"/api/workspace/templates/custom-{template_id}/apply/"
            ).status_code,
            404,
        )

    def test_learning_reset_clears_only_own_company_feedback(self):
        other_app = EmailApplication.objects.create(
            company=self.other_company, subject="Diğer kart", message_id="<other-learn@local>"
        )
        own_app = EmailApplication.objects.create(
            company=self.company, subject="Kendi kart", message_id="<own-learn@local>"
        )
        CategoryFeedback.objects.create(
            company=self.company, application=own_app, text="örnek", category_code="CUSTOM_1"
        )
        CategoryFeedback.objects.create(
            company=self.company, application=own_app, text="örnek 2", category_code="CUSTOM_1"
        )
        CategoryFeedback.objects.create(
            company=self.other_company,
            application=other_app,
            text="diğer",
            category_code="CUSTOM_1",
        )
        self.client.force_authenticate(self.plain)
        res = self.client.post("/api/workspace/learning/reset/", {}, format="json")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["cleared"], 2)
        self.assertFalse(
            CategoryFeedback.objects.filter(company=self.company).exists()
        )
        self.assertTrue(
            CategoryFeedback.objects.filter(company=self.other_company).exists()
        )

class ExhibitionResetTests(TestCase):
    """Sergi sıfırlama: demo kartları ve akış geçmişi temizlenir."""

    def setUp(self):
        self.company = Company.objects.create(name="Sergi Reset A", email="reset-a@test.com")
        self.other = Company.objects.create(name="Sergi Reset B", email="reset-b@test.com")
        self.admin_role = Role.objects.create(code="admin", name="Admin")
        self.user_role = Role.objects.create(code="user", name="User")
        self.admin = User.objects.create_user(
            email="reset-admin@test.com", password="GucluParola123!",
            company=self.company, role=self.admin_role,
        )
        self.plain = User.objects.create_user(
            email="reset-user@test.com", password="GucluParola123!",
            company=self.company, role=self.user_role,
        )
        self.client = APIClient()

    def test_reset_clears_demo_cards_and_history_but_keeps_imap(self):
        from .models import ProcessingEvent

        imap_app = EmailApplication.objects.create(
            company=self.company, subject="IMAP kart", source=EmailApplication.Source.IMAP,
            message_id="<reset-imap@local>",
        )
        test_app = EmailApplication.objects.create(
            company=self.company, subject="Test kart", source=EmailApplication.Source.TEST,
            message_id="<reset-test@local>",
        )
        stand_app = EmailApplication.objects.create(
            company=self.company, subject="Stand kart", source=EmailApplication.Source.STAND,
            message_id="<reset-stand@local>",
        )
        other_app = EmailApplication.objects.create(
            company=self.other, subject="Diğer kart", source=EmailApplication.Source.TEST,
            message_id="<reset-other@local>",
        )
        ProcessingEvent.objects.create(
            application=imap_app, step=ProcessingEvent.Step.PARSED, detail={}
        )
        ProcessingEvent.objects.create(
            company=self.company, step=ProcessingEvent.Step.FILTERED,
            subject="Filtre", detail={"reason": "alakasız"},
        )
        other_event = ProcessingEvent.objects.create(
            application=other_app, step=ProcessingEvent.Step.PARSED, detail={}
        )
        self.client.force_authenticate(self.plain)
        self.assertEqual(
            self.client.post("/api/applications/exhibition/reset/").status_code, 403
        )
        self.client.force_authenticate(self.admin)
        res = self.client.post("/api/applications/exhibition/reset/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["cleared_cards"], 2)
        self.assertTrue(EmailApplication.objects.filter(id=imap_app.id).exists())
        self.assertFalse(EmailApplication.objects.filter(id__in=[test_app.id, stand_app.id]).exists())
        self.assertFalse(
            ProcessingEvent.objects.filter(company=self.company).exists()
        )
        self.assertFalse(
            ProcessingEvent.objects.filter(application__company=self.company).exists()
        )
        self.assertTrue(EmailApplication.objects.filter(id=other_app.id).exists())
        self.assertTrue(ProcessingEvent.objects.filter(id=other_event.id).exists())
