from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Role

from .models import Company

User = get_user_model()


class CompanyApiTests(TestCase):
    def setUp(self):
        self.company_a = Company.objects.create(name="A Şirketi", email="a@test.com")
        self.company_b = Company.objects.create(name="B Şirketi", email="b@test.com")
        self.role = Role.objects.create(code="user", name="User")
        self.user_a = User.objects.create_user(
            email="a@test.com", password="GucluParola123!",
            company=self.company_a, role=self.role,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user_a)

    def test_get_own_company(self):
        res = self.client.get(f"/api/companies/{self.company_a.id}/")
        self.assertEqual(res.status_code, 200, res.content)
        self.assertEqual(res.data["name"], "A Şirketi")

    def test_get_other_company_404(self):
        res = self.client.get(f"/api/companies/{self.company_b.id}/")
        self.assertEqual(res.status_code, 404)

    def test_patch_own_company(self):
        res = self.client.patch(
            f"/api/companies/{self.company_a.id}/",
            {"phone": "0312 000 00 00"},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        self.company_a.refresh_from_db()
        self.assertEqual(self.company_a.phone, "0312 000 00 00")

    def test_patch_other_company_404(self):
        res = self.client.patch(
            f"/api/companies/{self.company_b.id}/",
            {"phone": "999"},
            format="json",
        )
        self.assertEqual(res.status_code, 404)
        self.company_b.refresh_from_db()
        self.assertEqual(self.company_b.phone, "")
