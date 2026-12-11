from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from support.models import Device, Incident


class WorkspaceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("workspace_owner")
        self.other = get_user_model().objects.create_user("workspace_other")
        self.device = Device.objects.create(owner=self.user, name="Local PC")
        self.other_device = Device.objects.create(owner=self.other, name="Other PC")
        self.client.force_login(self.user)

    def test_guest(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("chatbot_home")).status_code, 302)
        self.assertEqual(self.client.get(reverse("chatbot_new")).status_code, 302)

    def test_history_is_private(self):
        Incident.objects.create(
            owner=self.user,
            device=self.device,
            title="Owned session",
            description="Sample text",
        )
        Incident.objects.create(
            owner=self.other,
            device=self.other_device,
            title="Private other session",
            description="Sample text",
        )
        response = self.client.get(reverse("chatbot_home"))
        self.assertContains(response, "Owned session")
        self.assertNotContains(response, "Private other session")

    def test_new_session(self):
        response = self.client.post(
            reverse("chatbot_new"),
            {
                "device": self.device.pk,
                "title": "New chat",
                "description": "Máy tính chạy chậm khi mở nhiều ứng dụng.",
                "danger": "on",
            },
        )
        item = Incident.objects.get(owner=self.user)
        self.assertRedirects(
            response, reverse("chat", args=[item.pk]), fetch_redirect_response=False
        )
        self.assertEqual(item.status, "expert")
        self.assertTrue(item.danger)

    def test_cannot_use_other_device(self):
        response = self.client.post(
            reverse("chatbot_new"),
            {
                "device": self.other_device.pk,
                "title": "Invalid",
                "description": "Máy tính chạy chậm khi mở nhiều ứng dụng.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Incident.objects.exists())

    def test_quick_chat_creates_first_turn(self):
        from unittest.mock import patch
        from .models import ChatTurn

        text = "Máy tính chạy chậm khi mở nhiều ứng dụng."
        with patch("assistant_chat.workspace_views.respond") as respond:
            response = self.client.post(
                reverse("chatbot_home"), {"device": self.device.pk, "message": text}
            )
        item = Incident.objects.get(owner=self.user)
        turn = ChatTurn.objects.get(incident=item)
        self.assertEqual(turn.user_text, text)
        respond.assert_called_once_with(turn, item, [], snapshot=None)
        self.assertRedirects(
            response,
            reverse("chat", args=[item.pk]) + "#latest-turn",
            fetch_redirect_response=False,
        )

    def test_quick_chat_rejects_other_device(self):
        response = self.client.post(
            reverse("chatbot_home"),
            {
                "device": self.other_device.pk,
                "message": "Máy tính chạy chậm khi mở nhiều ứng dụng.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Incident.objects.exists())

    def test_quick_chat_danger(self):
        from .models import ChatTurn

        response = self.client.post(
            reverse("chatbot_home"),
            {
                "device": self.device.pk,
                "message": "Máy tính có mùi cháy khi hoạt động.",
                "danger": "on",
            },
        )
        item = Incident.objects.get(owner=self.user)
        self.assertEqual(item.status, "expert")
        self.assertEqual(ChatTurn.objects.get(incident=item).status, "blocked")

    def test_quick_chat_composer(self):
        response = self.client.get(reverse("chatbot_home"))
        self.assertContains(response, 'id="quick-composer"')
        self.assertContains(response, "data-topic=")
