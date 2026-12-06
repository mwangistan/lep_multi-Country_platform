from datetime import date

from django.urls import reverse
from rest_framework.test import APITestCase

from core.models import (
    Beneficiary,
    Country,
    District,
    Membership,
    OperationalRecord,
    Program,
    Role,
    User,
)


class ApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.westeros = Country.objects.create(name="Westeros")
        cls.essos = Country.objects.create(name="Essos")
        for country in (cls.westeros, cls.essos):
            program = Program.objects.create(country=country, name="Cash Transfer")
            district = District.objects.create(country=country, name="District 1")
            beneficiary = Beneficiary.objects.create(country=country, reference="0001")
            OperationalRecord.objects.create(
                country=country,
                beneficiary=beneficiary,
                program=program,
                district=district,
                registration_date=date(2026, 1, 1),
            )
        cls.westeros_program = cls.westeros.programs.get()
        cls.westeros_district = cls.westeros.districts.get()

        cls.lep_admin = cls.make_user("hq", Role.LEP_ADMIN, None)
        cls.westeros_admin = cls.make_user("w_admin", Role.COUNTRY_ADMIN, cls.westeros)
        cls.westeros_officer = cls.make_user("w_officer", Role.COUNTRY_OFFICER, cls.westeros)

    @staticmethod
    def make_user(username, role, country):
        user = User.objects.create_user(username=username, password="test-pass")
        Membership.objects.create(user=user, role=role, country=country)
        return user

    def new_record(self, **overrides):
        data = {
            "country": self.westeros.id,
            "beneficiary_reference": "0002",
            "program": self.westeros_program.id,
            "district": self.westeros_district.id,
            "registration_date": "2026-02-01",
        }
        return {**data, **overrides}

    def test_requires_authentication(self):
        response = self.client.get(reverse("api:country-list"))
        self.assertEqual(response.status_code, 401)

    def test_token_login_and_use(self):
        response = self.client.post(
            reverse("api:token"), {"username": "w_admin", "password": "test-pass"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.json()['token']}")
        self.assertEqual(self.client.get(reverse("api:country-list")).status_code, 200)

    def test_token_login_rejects_wrong_password(self):
        response = self.client.post(
            reverse("api:token"), {"username": "w_admin", "password": "wrong"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_country_list_is_scoped_to_user(self):
        self.client.force_authenticate(self.westeros_admin)
        response = self.client.get(reverse("api:country-list"))
        self.assertEqual([c["name"] for c in response.json()["results"]], ["Westeros"])

    def test_other_country_detail_returns_404(self):
        self.client.force_authenticate(self.westeros_admin)
        response = self.client.get(reverse("api:country-detail", args=[self.essos.id]))
        self.assertEqual(response.status_code, 404)

    def test_consolidated_dashboard_is_for_lep_admins_only(self):
        self.client.force_authenticate(self.westeros_admin)
        self.assertEqual(self.client.get(reverse("api:dashboard")).status_code, 403)

        self.client.force_authenticate(self.lep_admin)
        response = self.client.get(reverse("api:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["totals"]["beneficiaries"], 2)

    def test_officers_cannot_list_users(self):
        self.client.force_authenticate(self.westeros_officer)
        self.assertEqual(self.client.get(reverse("api:user-list")).status_code, 403)

    def test_record_list_is_scoped_to_user(self):
        self.client.force_authenticate(self.westeros_officer)
        response = self.client.get(reverse("api:record-list"))
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["country_name"], "Westeros")

    def test_officer_can_create_record_in_own_country(self):
        self.client.force_authenticate(self.westeros_officer)
        response = self.client.post(reverse("api:record-list"), self.new_record(), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], "registered")

    def test_cannot_create_record_in_other_country(self):
        self.client.force_authenticate(self.westeros_officer)
        response = self.client.post(
            reverse("api:record-list"), self.new_record(country=self.essos.id), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("country", response.json())

    def test_duplicate_registration_is_rejected(self):
        self.client.force_authenticate(self.westeros_officer)
        response = self.client.post(
            reverse("api:record-list"), self.new_record(beneficiary_reference="0001"), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("beneficiary_reference", response.json())

    def test_lep_admin_cannot_create_records(self):
        self.client.force_authenticate(self.lep_admin)
        response = self.client.post(reverse("api:record-list"), self.new_record(), format="json")
        self.assertEqual(response.status_code, 403)
