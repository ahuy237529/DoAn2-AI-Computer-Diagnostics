from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Device, Incident


class ManagementUITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model()
        cls.user = users.objects.create_user(username="management-user")
        cls.other = users.objects.create_user(username="management-other")
        cls.device = Device.objects.create(owner=cls.user, name="Own laptop")
        cls.foreign = Device.objects.create(owner=cls.other, name="Hidden laptop")
        cls.case = Incident.objects.create(
            owner=cls.user,
            device=cls.device,
            title="Network sample",
            description="Network not working",
            status="open",
        )
        cls.danger = Incident.objects.create(
            owner=cls.user,
            device=cls.device,
            title="Danger sample",
            description="Unsafe battery",
            danger=True,
            status="expert",
        )
        Incident.objects.create(
            owner=cls.other,
            device=cls.foreign,
            title="Hidden incident",
            description="Private",
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_devices_private_and_actions(self):
        response = self.client.get(reverse("devices"))
        self.assertContains(response, "Own laptop")
        self.assertNotContains(response, "Hidden laptop")
        self.assertContains(response, reverse("device_edit", args=[self.device.pk]))
        self.assertContains(response, "management72.js")

    def test_invalid_device_form_remains_open(self):
        response = self.client.post(
            reverse("devices"), {"name": "", "operating_system": "Windows 11"}
        )
        self.assertContains(response, 'id="add-device" open')
        self.assertTrue(response.context["form"].errors)

    def test_filtered_cases_and_private_history(self):
        response = self.client.get(
            reverse("dashboard"), {"q": "Network", "status": "open"}
        )
        self.assertContains(response, "Network sample")
        self.assertNotContains(response, "Danger sample")
        self.assertNotContains(response, "Hidden incident")
        self.assertContains(response, reverse("chat", args=[self.case.pk]))

    def test_danger_has_no_chat_or_guided_links(self):
        response = self.client.get(reverse("incident", args=[self.danger.pk]))
        self.assertContains(response, "Đã dừng hướng dẫn tự xử lý")
        self.assertNotContains(response, reverse("chat", args=[self.danger.pk]))
        self.assertNotContains(response, reverse("guided", args=[self.danger.pk]))

    def test_foreign_incident_and_device_denied(self):
        self.assertEqual(
            self.client.get(reverse("device_edit", args=[self.foreign.pk])).status_code,
            404,
        )
        foreign = Incident.objects.get(owner=self.other)
        self.assertEqual(
            self.client.get(reverse("incident", args=[foreign.pk])).status_code, 404
        )
