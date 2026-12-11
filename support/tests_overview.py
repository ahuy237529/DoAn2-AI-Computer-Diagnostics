from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Device, Incident
from .diagnostics_models import SystemDiagnosticRecord


class OverviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("overview_staff", is_staff=True)
        cls.other = get_user_model().objects.create_user("overview_other")
        device = Device.objects.create(owner=cls.user, name="My PC")
        foreign = Device.objects.create(owner=cls.other, name="Other private PC")
        Incident.objects.create(
            owner=cls.user,
            device=device,
            title="My case",
            description="Test",
            status="resolved",
        )
        Incident.objects.create(
            owner=cls.other,
            device=foreign,
            title="Other private case",
            description="Test",
        )
        cls.record = SystemDiagnosticRecord.objects.create(
            owner=cls.user, status="scan", snapshot={"cpu": {"percent": 23}}
        )
        SystemDiagnosticRecord.objects.create(
            owner=cls.other, status="scan", snapshot={"cpu": {"percent": 99}}
        )

    def test_guest_redirect(self):
        self.assertEqual(self.client.get(reverse("overview")).status_code, 302)

    def test_counts_and_private_cases(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("overview"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total"], 1)
        self.assertEqual(response.context["resolved"], 1)
        self.assertEqual(response.context["device_count"], 1)
        self.assertContains(response, "My case")
        self.assertNotContains(response, "Other private case")

    def test_latest_owned_local_record(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("overview"), REMOTE_ADDR="127.0.0.1")
        self.assertEqual(response.context["latest"], self.record)
        self.assertEqual(response.context["metrics"], [{"label": "CPU", "value": 23}])

    def test_remote_and_nonstaff_cannot_see_metrics(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("overview"), REMOTE_ADDR="192.0.2.1")
        self.assertIsNone(response.context["latest"])
        self.assertNotContains(response, "Lần kiểm tra máy tính gần nhất")
        self.client.force_login(self.other)
        response = self.client.get(reverse("overview"), REMOTE_ADDR="127.0.0.1")
        self.assertIsNone(response.context["latest"])
        self.assertNotContains(response, "Lần kiểm tra máy tính gần nhất")

    def test_read_only(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(reverse("overview")).status_code, 405)
