import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from companies.models import Company

from accounts.models import Role

from .classifier import classify
from .models import EmailApplication, PredictionHistory

User = get_user_model()


class ClassifierTests(TestCase):
    def test_frontend_keywords(self):
        category, confidence = classify("React ve TypeScript ile frontend geliştirdim, CSS yazdım.")
        self.assertEqual(category, "Frontend Developer")
        self.assertGreater(confidence, 0)

    def test_backend_keywords(self):
        category, _ = classify("Django ile backend API geliştirdim, PostgreSQL kullandım.")
        self.assertEqual(category, "Backend Developer")

    def test_data_keywords(self):
        category, _ = classify("Veri bilimci olarak makine öğrenmesi modelleri eğittim.")
        self.assertEqual(category, "Data Scientist")

    def test_network_keywords(self):
        category, _ = classify("Network engineer olarak TCP/IP ve firewall yapılandırdım.")
        self.assertEqual(category, "Network Engineer")

    def test_unclassified_when_no_match(self):
        category, confidence = classify("Merhaba, genel başvurumdur.")
        self.assertEqual(category, "")
        self.assertEqual(confidence, 0.0)

    def test_empty_text(self):
        self.assertEqual(classify(""), ("", 0.0))

    def test_hf_adapter_falls_back_to_rules_without_transformers(self):
        # Test ortamında transformers kurulu değil; HF yolu sessizce
        # kural tabanlı adapter'a düşmeli (seam davranışı).
        with patch.dict(os.environ, {"CLASSIFIER_ADAPTER": "hf"}):
            category, _ = classify("React ile frontend geliştirdim, CSS yazdım.")
        self.assertEqual(category, "Frontend Developer")

    def test_turkish_uppercase_normalization(self):
        category, _ = classify("FRONTEND alanında çalışmak istiyorum, CSS biliyorum.")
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

    def test_unauthenticated_rejected(self):
        self.client.force_authenticate(None)
        res = self.client.get("/api/applications/")
        self.assertEqual(res.status_code, 401)
