from types import SimpleNamespace
import json
from unittest import TestCase
from .conversation_context import compact_history, retrieval_query, HISTORY_CHARS


def turn(text, questions=(), steps=(), summary=""):
    return SimpleNamespace(
        user_text=text,
        status="answered",
        answer={"summary": summary, "questions": list(questions), "steps": list(steps)},
    )


class ConversationContextTests(TestCase):
    def test_short_reply_uses_latest_question(self):
        q = retrieval_query(
            "Máy mất mạng",
            "Có",
            [turn("Máy mất mạng", ["Điện thoại vào Wi-Fi được không?"])],
        )
        self.assertIn("Điện thoại", q)
        self.assertIn("Máy mất mạng", q)

    def test_explicit_new_topic_not_expanded(self):
        self.assertEqual(
            retrieval_query(
                "Màn hình đen", "Loa không phát tiếng", [turn("Màn hình đen")]
            ),
            "Loa không phát tiếng",
        )

    def test_followup_uses_recent_topic(self):
        q = retrieval_query(
            "Màn hình đen",
            "Đã thử nhưng vẫn lỗi",
            [turn("Màn hình đen"), turn("Wi-Fi mất Internet")],
        )
        self.assertIn("Wi-Fi", q)
        self.assertNotIn("Màn hình đen", q)

    def test_short_without_referent(self):
        self.assertEqual(retrieval_query("Máy mất mạng", "Có", []), "Có")

    def test_history_retains_eight_small_turns(self):
        result = compact_history([turn(str(i), ["Câu hỏi?"]) for i in range(12)])
        self.assertEqual([r["user"] for r in result], list(map(str, range(4, 12))))
        self.assertEqual(result[-1]["previous_questions"], ["Câu hỏi?"])

    def test_history_budget(self):
        result = compact_history(
            [
                turn(
                    "a" * 2000,
                    ["q" * 400] * 3,
                    [{"id": "A1:S1", "text": "s" * 1000}] * 3,
                    "b" * 2000,
                )
                for _ in range(8)
            ]
        )
        self.assertTrue(result)
        self.assertLessEqual(len(json.dumps(result, ensure_ascii=False)), HISTORY_CHARS)
