import os
from unittest.mock import patch
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Device, Category, Incident
from .services.triage import suggest_category
from .services.ai_classifier import predict_group, get_bundle, ModelUnavailable
from django.core.management import call_command


class AIIntegrationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)
        cls.user = get_user_model().objects.create_user(
            "ai_user", password="Test-ai-Only!237529"
        )
        cls.device = Device.objects.create(owner=cls.user, name="Laptop AI demo")

    def test_real_uploaded_model(self):
        import json
        from pathlib import Path
        from django.conf import settings

        model, manifest = get_bundle()

        self.assertIsInstance(manifest["samples"], int)

        self.assertGreater(manifest["samples"], 0)

        self.assertEqual(set(model.classes_), set(manifest["label_mapping"]))

        self.assertEqual(manifest["model_role"], "development_only")

        split_path = (
            Path(settings.BASE_DIR) / "ai_models" / "current" / "split_manifest.json"
        )

        self.assertTrue(split_path.is_file())

        splits = json.loads(split_path.read_text(encoding="utf-8"))

        expected_samples = len(splits["train"]) + len(splits["validation"])

        self.assertEqual(manifest["samples"], expected_samples)

        self.assertEqual(
            predict_group(
                "Máy đã vào Windows nhưng màn hình đen, " "vẫn nghe âm thanh."
            )[0],
            "display",
        )

    @patch.dict(os.environ, {"DOAN2_AI_MODE": "off"})
    def test_off_keeps_rules(self):
        category, reason = suggest_category(
            "Máy đã vào Windows nhưng màn hình đen.", Category.objects.all()
        )
        self.assertEqual(category.name, "Hiển thị")
        self.assertIn("Đối chiếu cụm từ", reason)

    @patch.dict(os.environ, {"DOAN2_AI_MODE": "on"})
    def test_on_uses_real_model_and_saves_session(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("create_incident"),
            {
                "device": self.device.pk,
                "title": "Thử AI",
                "description": "Máy đã vào Windows nhưng màn hình đen, vẫn nghe âm thanh.",
            },
        )
        item = Incident.objects.get()
        self.assertEqual(item.category.name, "Hiển thị")
        self.assertIn("AI thử nghiệm", item.triage_reason)
        response = self.client.get(reverse("incident", args=[item.pk]))
        self.assertContains(response, "AI thử nghiệm")
        self.assertContains(response, "GỢI Ý NHÓM LỖI")

    @patch.dict(os.environ, {"DOAN2_AI_MODE": "on"})
    def test_failed_load_falls_back_explicitly(self):
        with patch(
            "support.services.ai_classifier.predict_group",
            side_effect=ModelUnavailable("missing"),
        ):
            category, reason = suggest_category(
                "Máy đã vào Windows nhưng màn hình đen.", Category.objects.all()
            )
        self.assertEqual(category.name, "Hiển thị")
        self.assertIn("đang dùng quy tắc", reason)

    @patch.dict(os.environ, {"DOAN2_AI_MODE": "on"})
    def test_missing_category_does_not_assign_other(self):
        category, reason = suggest_category(
            "Máy đã vào Windows nhưng màn hình đen, vẫn nghe âm thanh.", []
        )
        self.assertIsNone(category)
        self.assertIn("CSDL chưa có", reason)

    def test_no_vocabulary(self):
        label, message = predict_group("zzzzzzzzzzzzzzzzzzzzzz qqqqqqqqqqqq")
        self.assertIsNone(label)

    def test_too_short(self):
        self.assertIsNone(predict_group("máy lỗi")[0])

    @patch.dict(os.environ, {"DOAN2_AI_MODE": "on"})
    def test_danger_bypasses_model(self):
        self.client.force_login(self.user)
        with patch(
            "support.services.ai_classifier.predict_group",
            side_effect=AssertionError("must not classify danger"),
        ):
            self.client.post(
                reverse("create_incident"),
                {
                    "device": self.device.pk,
                    "title": "Dấu hiệu nguy hiểm",
                    "description": "Máy có dấu hiệu pin phồng và nóng bất thường.",
                    "danger": "on",
                },
            )
        item = Incident.objects.get()
        self.assertEqual(item.status, "expert")
        self.assertIsNone(item.category)
