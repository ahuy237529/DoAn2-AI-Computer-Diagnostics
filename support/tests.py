from io import BytesIO
from tempfile import TemporaryDirectory
from PIL import Image
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from .models import Device, Incident, Category, Article
from .services.triage import suggest_category


class WorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)
        cls.user = get_user_model().objects.create_user(
            "huy", password="Test-Only!12345"
        )
        cls.other = get_user_model().objects.create_user(
            "other", password="Other-Only!12345"
        )
        cls.device = Device.objects.create(owner=cls.user, name="Laptop demo")
        cls.foreign = Device.objects.create(owner=cls.other, name="Private laptop")

    def setUp(self):
        self.client.force_login(self.user)

    def payload(self, **extra):
        data = {
            "device": self.device.pk,
            "title": "Màn hình lỗi",
            "description": "Máy đã vào Windows nhưng màn hình đen.",
        }
        data.update(extra)
        return data

    def test_public_and_login_pages(self):
        self.client.logout()
        for name in ["home", "knowledge", "login", "register"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_registration(self):
        self.client.logout()
        response = self.client.post(
            reverse("register"),
            {
                "username": "newuser",
                "password1": "New-User!58371",
                "password2": "New-User!58371",
            },
        )
        self.assertRedirects(response, reverse("dashboard"))

    def test_create_incident_and_note_and_status(self):
        response = self.client.post(reverse("create_incident"), self.payload())
        item = Incident.objects.get()
        self.assertRedirects(response, reverse("incident", args=[item.pk]))
        self.assertEqual(item.category.name, "Hiển thị")
        self.client.post(
            reverse("incident", args=[item.pk]),
            {
                "action": "note",
                "content": "Có hiện logo. Đã kiểm tra màn hình ngoài, chưa có hình.",
            },
        )
        self.assertEqual(item.notes.count(), 1)
        self.client.post(
            reverse("incident", args=[item.pk]),
            {"action": "status", "status": "resolved"},
        )
        item.refresh_from_db()
        self.assertEqual(item.status, "resolved")

    def test_foreign_device_rejected(self):
        response = self.client.post(
            reverse("create_incident"), self.payload(device=self.foreign.pk)
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Incident.objects.exists())

    def test_owner_isolation(self):
        item = Incident.objects.create(
            owner=self.other,
            device=self.foreign,
            title="Private",
            description="Private details",
        )
        url = reverse("incident", args=[item.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(
            self.client.post(
                url, {"action": "status", "status": "resolved"}
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(reverse("incident_image", args=[item.pk])).status_code, 404
        )
        self.assertNotContains(self.client.get(reverse("dashboard")), "Private details")

    def test_image_upload_and_private_access(self):
        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            buf = BytesIO()
            Image.new("RGB", (40, 40), "blue").save(buf, "PNG")
            image = SimpleUploadedFile(
                "test.png", buf.getvalue(), content_type="image/png"
            )
            self.client.post(reverse("create_incident"), self.payload(image=image))
            item = Incident.objects.get()
            self.assertTrue(item.image.name.endswith(".jpg"))
            response = self.client.get(reverse("incident_image", args=[item.pk]))
            self.assertEqual(response.status_code, 200)
            response.close()
            self.client.force_login(self.other)
            self.assertEqual(
                self.client.get(reverse("incident_image", args=[item.pk])).status_code,
                404,
            )

    def test_invalid_image(self):
        image = SimpleUploadedFile(
            "fake.jpg", b"not an image", content_type="image/jpeg"
        )
        self.client.post(reverse("create_incident"), self.payload(image=image))
        self.assertFalse(Incident.objects.exists())

    def test_danger_suppresses_steps(self):
        self.client.post(reverse("create_incident"), self.payload(danger="on"))
        item = Incident.objects.get()
        self.assertEqual(item.status, "expert")
        self.assertIsNone(item.category)
        response = self.client.get(reverse("incident", args=[item.pk]))
        self.assertNotContains(response, "Windows + Ctrl + Shift + B")

    def test_ambiguous_and_unknown(self):
        for text in ["Máy bị lỗi không rõ biểu hiện", "màn hình đen và wifi"]:
            category, _ = suggest_category(text, Category.objects.all())
            self.assertIsNone(category)

    def test_ascii_text(self):
        category, _ = suggest_category("may co man hinh den", Category.objects.all())
        self.assertEqual(category.name, "Hiển thị")

    def test_seed_idempotent(self):
        call_command("seed_data", verbosity=0)
        self.assertEqual(Category.objects.count(), 8)
        self.assertEqual(Article.objects.count(), 3)

    def test_csrf_enforced(self):
        from django.test import Client

        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(
            client.post(reverse("devices"), {"name": "Test"}).status_code, 403
        )

    def test_drafts_hidden(self):
        Article.objects.update(published=False)
        self.assertNotContains(
            self.client.get(reverse("knowledge")),
            "Ghi nhận mã lỗi khi Windows dừng đột ngột",
        )
