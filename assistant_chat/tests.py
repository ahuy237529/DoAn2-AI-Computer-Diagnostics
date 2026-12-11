import os, uuid, json, copy
from datetime import date
from unittest.mock import patch
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.management import call_command
from support.models import Device, Incident, Article
from .models import ChatTurn
from .retrieval import retrieve, query_for
from .provider import (
    validate_answer,
    InvalidAnswer,
    BackendUnavailable,
    generate,
    config,
)


class ChatTests(TestCase):
    def setUp(self):
        call_command("seed_data", verbosity=0)
        self.user = get_user_model().objects.create_user(
            "chat_user", password="Test!ChatUser1"
        )
        self.other = get_user_model().objects.create_user(
            "chat_other", password="Test!ChatOther1"
        )
        self.device = Device.objects.create(owner=self.user, name="Acer Nitro 5")
        self.item = Incident.objects.create(
            owner=self.user,
            device=self.device,
            title="Màn hình đen",
            description="Máy đã vào Windows nhưng màn hình đen, vẫn nghe âm thanh.",
        )
        self.client.force_login(self.user)
        self.url = reverse("chat", args=[self.item.pk])
        self.env = patch.dict(
            os.environ,
            {
                "DOAN2_CHAT_MODE": "search",
                "DOAN2_CHAT_MODEL": "",
                "DOAN2_OLLAMA_URL": "http://127.0.0.1:11434",
            },
        )
        self.env.start()
        self.addCleanup(self.env.stop)

    def post(self, text=None, **extra):
        data = {
            "message": text or self.item.description,
            "request_id": str(uuid.uuid4()),
        }
        data.update(extra)
        return self.client.post(self.url, data)

    def docs(self):
        return retrieve(self.item.description)

    def raw(self):
        docs = self.docs()
        return dict(
            summary="Cần kiểm tra thông tin hiển thị.",
            questions=["Màn hình có con trỏ không?"],
            step_ids=[docs[0]["step_records"][0]["id"]],
            source_ids=[docs[0]["id"]],
            needs_expert=False,
        )

    def test_search_mode_no_llm_and_saved_sources(self):
        with patch(
            "assistant_chat.service.generate",
            side_effect=AssertionError("must not call model"),
        ):
            self.assertEqual(self.post().status_code, 302)
        turn = ChatTurn.objects.get()
        self.assertEqual(turn.status, "search")
        self.assertTrue(turn.sources)
        self.assertContains(self.client.get(self.url), "Trích dẫn tra cứu")
        self.assertContains(
            self.client.get(reverse("incident", args=[self.item.pk])),
            "Mở tra cứu / hội thoại",
        )

    def test_drafts_excluded(self):
        Article.objects.update(published=False)
        self.assertEqual(self.docs(), [])
        self.post()
        self.assertEqual(ChatTurn.objects.get().status, "no_sources")

    def test_unrelated_query_no_context_contamination(self):
        self.post("Tôi muốn mua vé máy bay ra Hà Nội tuần sau.")
        self.assertEqual(ChatTurn.objects.get().status, "no_sources")

    def test_followup_uses_incident_context(self):
        query = query_for(self.item, "Tôi đã thử nhưng vẫn không được.", [])
        self.assertIn(self.item.description, query)
        self.assertTrue(retrieve(query))

    def test_reject_invalid_source_and_step(self):
        for key, value in [("source_ids", ["NOT_REAL"]), ("step_ids", ["A0:S0"])]:
            raw = self.raw()
            raw[key] = value
            with self.assertRaises(InvalidAnswer):
                validate_answer(raw, self.docs())

    def test_expert_response_suppresses_steps(self):
        raw = self.raw()
        raw["needs_expert"] = True
        self.assertEqual(validate_answer(raw, self.docs())["steps"], [])

    def test_rendered_step_is_exact_source_text(self):
        raw = self.raw()
        result = validate_answer(raw, self.docs())
        self.assertEqual(
            result["steps"][0]["text"], self.docs()[0]["step_records"][0]["text"]
        )

    def test_ollama_reply_and_context_payload(self):
        with patch.dict(
            os.environ, {"DOAN2_CHAT_MODE": "ollama", "DOAN2_CHAT_MODEL": "test-local"}
        ):
            with patch(
                "assistant_chat.provider.request_json",
                return_value={
                    "done": True,
                    "message": {"content": json.dumps(self.raw())},
                },
            ) as request:
                self.post()
        turn = ChatTurn.objects.get()
        self.assertEqual(turn.status, "answered")
        path, payload = request.call_args.args
        self.assertEqual(path, "/api/chat")
        self.assertFalse(payload["stream"])
        self.assertIn("format", payload)
        self.assertEqual(payload["model"], "test-local")
        self.assertContains(self.client.get(self.url), "AI có tra cứu tài liệu")

    def test_backend_down_uses_explicit_excerpts(self):
        with patch.dict(
            os.environ, {"DOAN2_CHAT_MODE": "ollama", "DOAN2_CHAT_MODEL": "test-local"}
        ):
            with patch(
                "assistant_chat.service.generate",
                side_effect=BackendUnavailable("Ollama chưa chạy"),
            ):
                self.post()
        turn = ChatTurn.objects.get()
        self.assertEqual(turn.status, "unavailable")
        self.assertTrue(turn.answer["steps"])
        self.assertIn("backend_notice", turn.answer)

    def test_invalid_answer_not_shown(self):
        with patch.dict(
            os.environ, {"DOAN2_CHAT_MODE": "ollama", "DOAN2_CHAT_MODEL": "test-local"}
        ):
            with patch(
                "assistant_chat.provider.request_json",
                return_value={"done": True, "message": {"content": "not json"}},
            ):
                self.post()
        turn = ChatTurn.objects.get()
        self.assertEqual(turn.status, "unavailable")
        self.assertNotIn("not json", turn.answer["summary"])

    def test_actual_backend_unavailable_handled(self):
        from urllib.error import URLError
        from .provider import request_json

        with patch("assistant_chat.provider.build_opener") as make:
            make.return_value.open.side_effect = URLError("offline")
            with self.assertRaises(BackendUnavailable):
                request_json("/api/tags")

    def test_same_request_id_does_not_duplicate(self):
        identifier = str(uuid.uuid4())
        self.post(request_id=identifier)
        self.post(request_id=identifier)
        self.assertEqual(ChatTurn.objects.count(), 1)
        self.assertEqual(
            self.post("Nội dung khác", request_id=identifier).status_code, 409
        )

    def test_ownership_and_anonymous(self):
        self.post()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.post().status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_danger_never_calls_provider(self):
        with patch(
            "assistant_chat.service.generate",
            side_effect=AssertionError("must not call model"),
        ):
            self.post(danger="on")
        self.item.refresh_from_db()
        self.assertTrue(self.item.danger)
        self.assertEqual(self.item.status, "expert")
        self.assertEqual(ChatTurn.objects.get().status, "blocked")

    def test_danger_applies_on_duplicate_form(self):
        identifier = str(uuid.uuid4())
        self.post(request_id=identifier)
        self.post(request_id=identifier, danger="on")
        self.item.refresh_from_db()
        self.assertTrue(self.item.danger)
        self.assertNotContains(self.client.get(self.url), "Windows + Ctrl + Shift + B")

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(
            client.post(
                self.url, {"message": "Màn hình đen", "request_id": str(uuid.uuid4())}
            ).status_code,
            403,
        )

    def test_remote_endpoint_rejected(self):
        for url in [
            "https://example.com",
            "http://127.0.0.1:11434/remote",
            "http://localhost:11434?x=1",
        ]:
            with patch.dict(os.environ, {"DOAN2_OLLAMA_URL": url}):
                with self.assertRaises(BackendUnavailable):
                    config()

    def test_no_https_source_is_not_selected(self):
        Article.objects.update(source_url="http://example.com")
        self.assertEqual(self.docs(), [])

    def test_context_includes_previous_steps_and_notes(self):
        self.post()
        prior = list(ChatTurn.objects.all())
        with patch.dict(os.environ, {"DOAN2_CHAT_MODEL": "test-local"}):
            with patch(
                "assistant_chat.provider.request_json",
                return_value={
                    "done": True,
                    "message": {"content": json.dumps(self.raw())},
                },
            ) as request:
                generate(
                    self.item,
                    "Tôi đã thử nhưng vẫn lỗi",
                    prior,
                    ["Đã kiểm tra cáp"],
                    self.docs(),
                )
        context = json.loads(request.call_args.args[1]["messages"][1]["content"])
        self.assertTrue(context["history"][0]["previous_steps"])
        self.assertEqual(context["recent_notes"], ["Đã kiểm tra cáp"])

    def test_incomplete_model_response_not_used(self):
        with patch.dict(os.environ, {"DOAN2_CHAT_MODEL": "test-local"}):
            with patch(
                "assistant_chat.provider.request_json",
                return_value={
                    "done": False,
                    "message": {"content": json.dumps(self.raw())},
                },
            ):
                with self.assertRaises(InvalidAnswer):
                    generate(self.item, "Màn hình đen", [], [], self.docs())

    def test_invented_url_rejected(self):
        raw = self.raw()
        raw["summary"] = "Xem https://example.com để sửa."
        with self.assertRaises(InvalidAnswer):
            validate_answer(raw, self.docs())

    def test_model_not_configured_falls_back(self):
        with patch.dict(
            os.environ, {"DOAN2_CHAT_MODE": "ollama", "DOAN2_CHAT_MODEL": ""}
        ):
            self.post()
        self.assertEqual(ChatTurn.objects.get().status, "unavailable")

    def test_no_model_call_without_sources(self):
        Article.objects.update(published=False)
        with patch.dict(
            os.environ, {"DOAN2_CHAT_MODE": "ollama", "DOAN2_CHAT_MODEL": "test-local"}
        ):
            with patch(
                "assistant_chat.service.generate",
                side_effect=AssertionError("must not call"),
            ):
                self.post()
        self.assertEqual(ChatTurn.objects.get().status, "no_sources")
