from django.test import TestCase
from django.urls import reverse

from .models import User


class HealthEndpointTests(TestCase):
    def test_health_endpoint_returns_ok(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


class DashboardTests(TestCase):
    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_dashboard_loads_for_logged_in_user(self):
        self.client.force_login(User.objects.create_user(username="user", password="test-pass"))
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
