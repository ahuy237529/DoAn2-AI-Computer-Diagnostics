import uuid, json, os
from unittest.mock import patch
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.management import call_command
from .models import Device, Incident, Article, Category
from assistant_chat.models import ChatTurn


class ReviewRegressionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)
        cls.user = get_user_model().objects.create_user(
            "review", password="ReviewOnly!2739"
        )
        cls.other = get_user_model().objects.create_user(
            "other_review", password="OtherReview!2739"
        )
        cls.device = Device.objects.create(owner=cls.user, name="Laptop học tập")
        cls.foreign = Device.objects.create(owner=cls.other, name="Thiết bị riêng tư")
        cls.item = Incident.objects.create(
            owner=cls.user,
            device=cls.device,
            title="Sự cố màn hình",
            description="Máy đã vào Windows nhưng màn hình đen, vẫn nghe âm thanh.",
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_no_device_has_clear_next_step(self):
        self.client.force_login(self.other)
        self.foreign.delete()
        response = self.client.get(reverse("create_incident"))
        self.assertContains(response, "Thêm thiết bị và tiếp tục")
        self.assertNotContains(response, 'id="id_description"')

    def test_new_device_continues_incident_with_owned_selection(self):
        response = self.client.post(
            reverse("devices") + "?next=incident",
            {
                "name": "Laptop mới",
                "model": "Acer",
                "operating_system": "Windows 11",
                "next": "incident",
            },
        )
        device = Device.objects.get(name="Laptop mới")
        self.assertRedirects(
            response, reverse("create_incident") + "?device=" + str(device.pk)
        )
        page = self.client.get(response.url)
        self.assertEqual(page.context["form"].initial["device"], device.pk)

    def test_foreign_preselection_ignored_and_edit_forbidden(self):
        response = self.client.get(
            reverse("create_incident") + "?device=" + str(self.foreign.pk)
        )
        self.assertNotIn("device", response.context["form"].initial)
        self.assertEqual(
            self.client.post(
                reverse("device_edit", args=[self.foreign.pk]), {"name": "stolen"}
            ).status_code,
            404,
        )

    def test_device_edit_updates_profile_without_creating_duplicate(self):
        response = self.client.post(
            reverse("device_edit", args=[self.device.pk]),
            {"name": "Tên mới", "model": "Acer", "operating_system": "Windows 11"},
        )
        self.assertRedirects(response, reverse("devices"))
        self.device.refresh_from_db()
        self.assertEqual(self.device.name, "Tên mới")
        self.assertEqual(Device.objects.filter(owner=self.user).count(), 1)

    def test_empty_post_is_bound_and_shows_field_errors(self):
        page = self.client.post(reverse("devices"), {})
        self.assertTrue(page.context["form"].is_bound)
        self.assertContains(page, "Vui lòng kiểm tra thông tin.")

    def test_status_filter_search_and_pagination_keep_filters(self):
        for i in range(12):
            Incident.objects.create(
                owner=self.user,
                device=self.device,
                title=f"Lỗi wifi {i}",
                description="Máy gặp lỗi mạng wifi",
                status="expert",
            )
        Incident.objects.create(
            owner=self.other,
            device=self.foreign,
            title="Dữ liệu người khác",
            description="wifi",
            status="expert",
        )
        page = self.client.get(reverse("dashboard"), {"q": "wifi", "status": "expert"})
        self.assertEqual(page.context["result_count"], 12)
        self.assertContains(page, "q=wifi&amp;status=expert&amp;page=2")
        self.assertNotContains(page, "Dữ liệu người khác")
        page = self.client.get(
            reverse("dashboard"), {"q": "wifi", "status": "expert", "page": 2}
        )
        self.assertEqual(len(page.context["incidents"]), 2)

    def test_knowledge_search_unaccented_and_category(self):
        group = Category.objects.get(name="Hiển thị")
        page = self.client.get(
            reverse("knowledge"), {"q": "man hinh den", "category": group.pk}
        )
        self.assertEqual(page.context["result_count"], 1)
        self.assertContains(page, "Màn hình đen: xác minh tình trạng hiển thị")
        self.assertNotContains(page, "Ghi nhận mã lỗi khi Windows dừng đột ngột")

    def test_knowledge_drafts_and_non_https_sources_hidden(self):
        Article.objects.update(source_url="http://example.com")
        self.assertEqual(
            self.client.get(reverse("knowledge")).context["result_count"], 0
        )

    def test_danger_cannot_be_reopened_or_resolved_by_manual_status(self):
        self.item.danger = True
        self.item.status = "expert"
        self.item.save()
        url = reverse("incident", args=[self.item.pk])
        for value in ["open", "resolved"]:
            self.assertEqual(
                self.client.post(
                    url, {"action": "status", "status": value}
                ).status_code,
                200,
            )
            self.item.refresh_from_db()
            self.assertEqual(self.item.status, "expert")
        page = self.client.get(url)
        self.assertNotContains(page, 'value="resolved"')
        self.assertNotContains(page, "Chọn cách hỗ trợ")

    def test_invalid_incident_action_rejected(self):
        self.assertEqual(
            self.client.post(
                reverse("incident", args=[self.item.pk]), {"action": "invalid"}
            ).status_code,
            400,
        )

    def test_login_preserves_requested_destination(self):
        self.client.logout()
        url = reverse("create_incident")
        page = self.client.get(reverse("login") + "?next=" + url)
        self.assertContains(page, 'name="next" value="' + url + '"')
        response = self.client.post(
            reverse("login"),
            {"username": "review", "password": "ReviewOnly!2739", "next": url},
        )
        self.assertRedirects(response, url)

    def test_chat_first_message_prefilled_and_danger_composer_hidden(self):
        url = reverse("chat", args=[self.item.pk])
        page = self.client.get(url)
        self.assertEqual(page.context["form"].initial["message"], self.item.description)
        self.item.danger = True
        self.item.save(update_fields=["danger"])
        self.assertNotContains(self.client.get(url), 'id="chat-form"')

    def test_existing_citation_survives_curated_step_replacement(self):
        with patch.dict(
            os.environ, {"DOAN2_CHAT_MODE": "ollama", "DOAN2_CHAT_MODEL": "test"}
        ):

            def reply(incident, message, prior, notes, docs):
                return {
                    "summary": "Thông tin tham khảo từ bài đã duyệt.",
                    "questions": [],
                    "steps": [],
                    "source_ids": [docs[0]["id"]],
                    "needs_expert": False,
                }

            with patch("assistant_chat.service.generate", side_effect=reply):
                self.client.post(
                    reverse("chat", args=[self.item.pk]),
                    {"message": self.item.description, "request_id": str(uuid.uuid4())},
                )
        turn = ChatTurn.objects.get()
        self.assertIn("GDISPLAY", turn.answer["source_ids"])
        self.assertTrue(any(i.startswith("A") for i in turn.answer["source_ids"]))
        self.assertEqual(
            set(turn.answer["source_ids"]), {d["id"] for d in turn.sources}
        )

    def test_new_danger_during_model_request_overrides_returned_instructions(self):
        with patch.dict(
            os.environ, {"DOAN2_CHAT_MODE": "ollama", "DOAN2_CHAT_MODEL": "test"}
        ):

            def reply(*args):
                Incident.objects.filter(pk=self.item.pk).update(
                    danger=True, status="expert"
                )
                return {
                    "summary": "ignored",
                    "questions": [],
                    "steps": [{"text": "must hide"}],
                    "source_ids": [],
                    "needs_expert": False,
                }

            with patch("assistant_chat.service.generate", side_effect=reply):
                self.client.post(
                    reverse("chat", args=[self.item.pk]),
                    {"message": self.item.description, "request_id": str(uuid.uuid4())},
                )
        turn = ChatTurn.objects.get()
        self.assertEqual(turn.status, "blocked")
        self.assertEqual(turn.answer["steps"], [])
