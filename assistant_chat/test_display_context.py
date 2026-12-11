"""Kiểm thử hồi quy theo hội thoại người dùng; Ollama được giả lập khi cần."""

import json, os, uuid
from unittest.mock import patch
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse
from support.models import Device, Incident, Article
from guidance.models import GuidedRun
from .models import ChatTurn
from .provider import BackendUnavailable
from .retrieval import retrieve
from .display_context import prepare_display, SOURCE


class DisplayConversationTests(TestCase):
    def setUp(self):
        call_command("seed_data", verbosity=0)
        self.user = get_user_model().objects.create_user(
            "display_user", password="TestDisplay!123"
        )
        device = Device.objects.create(owner=self.user, name="Acer Nitro 5")
        self.description = "Máy đã vào Windows nhưng màn hình đen, vẫn nghe âm thanh. Tôi đã thử Windows + Ctrl + Shift + B nhưng chưa được. Tôi nên kiểm tra gì tiếp?"
        self.item = Incident.objects.create(
            owner=self.user,
            device=device,
            title="Màn hình đen",
            description=self.description,
        )
        self.url = reverse("chat", args=[self.item.pk])
        self.client.force_login(self.user)
        env = patch.dict(
            os.environ,
            {
                "DOAN2_CHAT_MODE": "search",
                "DOAN2_CHAT_MODEL": "test-local",
                "DOAN2_OLLAMA_URL": "http://127.0.0.1:11434",
            },
        )
        env.start()
        self.addCleanup(env.stop)

    def send(self, message=None):
        response = self.client.post(
            self.url,
            {"message": message or self.description, "request_id": str(uuid.uuid4())},
        )
        self.assertEqual(response.status_code, 302)
        return ChatTurn.objects.latest("pk")

    def test_screenshot_moves_to_security_without_repeating_reset_or_known_questions(
        self,
    ):
        turn = self.send()
        answer = turn.answer
        self.assertEqual(answer["display_context"]["stage"], "security")
        text = " ".join(s["text"] for s in answer["steps"]) + " ".join(
            answer["questions"]
        )
        self.assertIn("Ctrl + Alt + Delete", text)
        self.assertNotIn("Shift + B", text)
        self.assertNotIn("âm thanh", str(answer["questions"]))
        self.assertNotIn("đăng nhập", str(answer["questions"]))
        page = self.client.get(self.url)
        self.assertContains(page, "Thông tin người dùng đã cung cấp")
        self.assertContains(page, "Vẫn nghe được âm thanh.")

    def test_yes_to_security_leads_to_explorer(self):
        self.send()
        turn = self.send("Có")
        self.assertEqual(turn.answer["display_context"]["stage"], "explorer")
        self.assertIn("Windows Explorer", turn.answer["steps"][0]["text"])

    def test_no_to_security_leads_to_output(self):
        self.send()
        turn = self.send("Không")
        self.assertEqual(turn.answer["display_context"]["stage"], "display_mode")
        self.assertIn("Windows + P", turn.answer["steps"][0]["text"])

    def test_full_security_confirmation_and_failed_explorer_advance(self):
        self.send()
        turn = self.send("Tôi đã nhấn Ctrl + Alt + Delete và thấy màn hình bảo mật.")
        self.assertEqual(turn.answer["display_context"]["stage"], "explorer")
        turn = self.send("Tôi đã thử nhưng vẫn lỗi.")
        self.assertEqual(turn.answer["display_context"]["stage"], "display_mode")

    def test_failed_output_recommends_expert_no_steps_or_auto_status_change(self):
        self.send()
        self.send("Không")
        turn = self.send("Không")
        self.assertTrue(turn.answer["needs_expert"])
        self.assertEqual(turn.answer["steps"], [])
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, "open")

    def test_report_restored_stops_actions_without_changing_incident(self):
        self.send()
        self.send("Có")
        turn = self.send("Có")
        self.assertEqual(turn.answer["display_context"]["stage"], "resolved")
        self.assertEqual(turn.answer["steps"], [])
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, "open")

    def test_uncertain_answer_stops_repeated_guidance(self):
        self.send()
        turn = self.send("Không rõ")
        self.assertEqual(turn.answer["steps"], [])
        self.assertTrue(turn.answer["needs_expert"])

    def test_changed_audio_fact_replaces_old_fact(self):
        self.send()
        turn = self.send("Màn hình vẫn đen nhưng bây giờ không còn nghe âm thanh.")
        self.assertFalse(turn.answer["display_context"]["facts"]["audio_present"])
        self.assertNotIn("Vẫn nghe được âm thanh.", turn.answer["confirmed_facts"])

    def test_new_windows_phase_correction_suppresses_desktop_instructions(self):
        self.send()
        turn = self.send("Màn hình đen, thực ra máy chưa vào Windows.")
        self.assertEqual(turn.answer["display_context"]["stage"], "wrong_scope")
        self.assertEqual(turn.answer["steps"], [])

    def test_unknown_phase_asks_before_desktop_actions(self):
        self.item.description = "Máy bị màn hình đen."
        self.item.save(update_fields=["description"])
        turn = self.send("Máy bị màn hình đen.")
        self.assertEqual(turn.answer["display_context"]["stage"], "ask_phase")
        self.assertEqual(turn.answer["steps"], [])
        turn = self.send("Có")
        self.assertEqual(turn.answer["display_context"]["stage"], "reset")
        turn = self.send("Không")
        self.assertEqual(turn.answer["display_context"]["stage"], "security")

    def test_other_problem_does_not_inherit_display_steps(self):
        self.send()
        turn = self.send("Tôi đã thử kết nối wifi nhưng vẫn lỗi mạng internet.")
        self.assertNotIn("display_context", turn.answer)
        self.assertNotIn("GDISPLAY", str(turn.sources))

    def test_negated_black_screen_not_routed_as_display(self):
        context = prepare_display(
            self.item, "Không phải màn hình đen, tôi bị lỗi bàn phím.", []
        )
        self.assertIsNone(context)

    def test_unpublished_article_cannot_enable_curated_source(self):
        Article.objects.update(published=False)
        with patch(
            "assistant_chat.service.generate",
            side_effect=AssertionError("no model without approved source"),
        ):
            turn = self.send()
        self.assertEqual(turn.status, "no_sources")
        self.assertEqual(turn.sources, [])

    def test_unrelated_source_cannot_enable_display_plan(self):
        Article.objects.filter(source_url=SOURCE).update(
            source_url="https://example.com/article"
        )
        turn = self.send()
        self.assertNotIn("display_context", turn.answer)
        self.assertNotIn("GDISPLAY", str(turn.sources))

    def test_selected_step_and_citation_are_from_curated_flow(self):
        from guidance.engine import FLOWS

        turn = self.send()
        self.assertEqual(
            turn.answer["steps"][0]["text"],
            FLOWS["black_screen"]["nodes"]["security"]["body"],
        )
        self.assertEqual(turn.sources[0]["url"], SOURCE)
        self.assertEqual(turn.answer["source_ids"], [turn.sources[0]["id"]])

    def test_backend_failure_remains_explicit_with_useful_next_step(self):
        with patch.dict(os.environ, {"DOAN2_CHAT_MODE": "ollama"}):
            with patch(
                "assistant_chat.service.generate",
                side_effect=BackendUnavailable("test offline"),
            ):
                turn = self.send()
        self.assertEqual(turn.status, "unavailable")
        self.assertIn("backend_notice", turn.answer)
        self.assertIn("Ctrl + Alt + Delete", turn.answer["steps"][0]["text"])
        self.assertContains(
            self.client.get(self.url), "Chưa gọi được mô hình / đang dùng tra cứu"
        )

    def test_conflicting_model_audio_summary_has_explicit_replacement(self):
        doc = retrieve(self.description)[0]
        raw = {
            "summary": "Có thể do lỗi đầu ra âm thanh.",
            "questions": ["Bạn còn nghe âm thanh không?"],
            "step_ids": [doc["step_records"][0]["id"]],
            "source_ids": [doc["id"]],
            "needs_expert": False,
        }
        with patch.dict(os.environ, {"DOAN2_CHAT_MODE": "ollama"}):
            with patch(
                "assistant_chat.provider.request_json",
                return_value={"done": True, "message": {"content": json.dumps(raw)}},
            ) as request:
                turn = self.send()
        self.assertEqual(turn.status, "answered")
        self.assertNotIn("lỗi đầu ra âm thanh", turn.answer["summary"])
        self.assertIn("adjustment_notice", turn.answer)
        self.assertEqual(turn.answer["original_model_summary"], raw["summary"])
        self.assertNotIn(raw["questions"][0], turn.answer["questions"])
        self.assertIn("thong_tin_da_xac_nhan", str(request.call_args.args[1]))

    def test_model_expert_decision_does_not_reintroduce_actions(self):
        answer = {
            "summary": "Cần kỹ thuật viên.",
            "questions": [],
            "steps": [],
            "source_ids": [],
            "needs_expert": True,
        }
        with patch.dict(os.environ, {"DOAN2_CHAT_MODE": "ollama"}):
            with patch("assistant_chat.service.generate", return_value=answer):
                turn = self.send()
        self.assertTrue(turn.answer["needs_expert"])
        self.assertEqual(turn.answer["steps"], [])

    def test_guided_answers_are_used_once_then_latest_chat_correction_wins(self):
        GuidedRun.objects.create(
            incident=self.item,
            scenario="black_screen",
            flow_version=1,
            answers=[
                {"node": "start", "choice": "1"},
                {"node": "security", "choice": "0"},
            ],
            revision=2,
        )
        turn = self.send()
        self.assertEqual(turn.answer["display_context"]["stage"], "explorer")
        turn = self.send("Tôi nhầm, Ctrl + Alt + Delete không hiện màn hình bảo mật.")
        self.assertEqual(turn.answer["display_context"]["stage"], "display_mode")
        turn = self.send("Màn hình vẫn đen.")
        self.assertEqual(turn.answer["display_context"]["stage"], "display_mode")

    def test_guided_cannot_continue_stops_chat_actions(self):
        GuidedRun.objects.create(
            incident=self.item,
            scenario="black_screen",
            flow_version=1,
            answers=[{"node": "start", "choice": "2"}],
            revision=1,
        )
        turn = self.send()
        self.assertTrue(turn.answer["needs_expert"])
        self.assertEqual(turn.answer["steps"], [])

    def test_saying_still_black_does_not_claim_user_tried_the_suggested_step(self):
        self.send()
        turn = self.send("Màn hình vẫn đen.")
        self.assertEqual(turn.answer["display_context"]["stage"], "security")
        self.assertIsNone(turn.answer["display_context"]["facts"]["security_visible"])

    def test_corrected_fact_survives_beyond_four_turn_history_window(self):
        self.send()
        self.send("Màn hình vẫn đen, không còn nghe âm thanh.")
        for unused in range(5):
            turn = self.send("Màn hình vẫn đen.")
        self.assertFalse(turn.answer["display_context"]["facts"]["audio_present"])

    def test_existing_danger_block_is_not_overridden(self):
        self.item.danger = True
        self.item.save(update_fields=["danger"])
        with patch(
            "assistant_chat.service.generate",
            side_effect=AssertionError("danger must not invoke model"),
        ):
            turn = self.send()
        self.assertEqual(turn.status, "blocked")
        self.assertEqual(turn.answer["steps"], [])
