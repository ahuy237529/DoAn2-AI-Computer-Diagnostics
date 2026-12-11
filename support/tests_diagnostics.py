from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class DiagnosticsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="diag", password="test-password", is_staff=True
        )
        self.url = reverse("system_diagnostics")

    def test_guest_redirected(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_nonstaff_redirected(self):
        self.user.is_staff = False
        self.user.save()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.url).status_code, 302)

    @patch("support.diagnostics_views.collect_snapshot")
    def test_get_does_not_collect(self, collect):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        collect.assert_not_called()

    def test_remote_denied(self):
        self.client.force_login(self.user)
        self.assertEqual(
            self.client.get(self.url, REMOTE_ADDR="192.0.2.1").status_code, 403
        )

    @patch("support.diagnostics_views.collect_snapshot")
    def test_post(self, collect):
        self.client.force_login(self.user)
        collect.return_value = {
            "captured_at": "2026-12-07T00:00:00Z",
            "os": {"system": "Windows", "release": "11", "architecture": "AMD64"},
            "cpu": {"percent": 95, "physical_cores": 4, "logical_cores": 8},
            "ram": {
                "percent": 50,
                "total_bytes": 1024**3,
                "available_bytes": 512 * 1024**2,
            },
            "disk": {"percent": 50, "path": "C:", "free_bytes": 1024**3},
            "battery": None,
            "uptime_seconds": 3600,
            "top_memory_processes": [],
        }
        response = self.client.post(self.url)
        self.assertContains(response, "Vượt ngưỡng cảnh báo")
        self.assertContains(response, "Không có dữ liệu")
        collect.assert_called_once()
