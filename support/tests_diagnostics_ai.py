import json
from unittest.mock import patch
from django.test import SimpleTestCase, TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from assistant_chat.provider import BackendUnavailable, InvalidAnswer
from .services.diagnostics_ai import analyze_snapshot

SNAPSHOT = {
    "captured_at": "2026-12-07T00:00:00Z",
    "os": {"system": "Windows", "release": "11", "architecture": "AMD64"},
    "cpu": {"percent": 95, "physical_cores": 4, "logical_cores": 8},
    "ram": {"percent": 50, "total_bytes": 1024**3, "available_bytes": 512 * 1024**2},
    "disk": {"percent": 50, "path": "C:", "free_bytes": 1024**3},
    "battery": None,
    "uptime_seconds": 3600,
    "top_memory_processes": [{"name": "private-process", "rss_bytes": 1000}],
}
FINDINGS = [{"component": "cpu"}]


class DiagnosticsAIServiceTests(SimpleTestCase):
    @patch(
        "support.services.diagnostics_ai.provider.config",
        return_value=("ollama", "qwen2.5:7b", "http://127.0.0.1:11434"),
    )
    @patch("support.services.diagnostics_ai.provider.request_json")
    def test_valid_and_minimal_payload(self, call, config):
        call.return_value = {
            "done": True,
            "message": {
                "content": json.dumps({"summary": "CPU cao", "advice_ids": ["cpu"]})
            },
        }
        result = analyze_snapshot(SNAPSHOT, FINDINGS)
        self.assertEqual(result["summary"], "CPU cao")
        self.assertEqual(len(result["advice"]), 1)
        self.assertNotIn("private-process", json.dumps(call.call_args.args[1]))

    @patch(
        "support.services.diagnostics_ai.provider.config",
        return_value=("ollama", "qwen2.5:7b", "http://127.0.0.1:11434"),
    )
    @patch("support.services.diagnostics_ai.provider.request_json")
    def test_reject_unknown_advice(self, call, config):
        call.return_value = {
            "done": True,
            "message": {
                "content": json.dumps({"summary": "CPU cao", "advice_ids": ["unknown"]})
            },
        }
        with self.assertRaises(InvalidAnswer):
            analyze_snapshot(SNAPSHOT, FINDINGS)


class DiagnosticsAIViewTests(TestCase):
    def setUp(self):
        self.client.force_login(
            get_user_model().objects.create_user(username="diag_ai", is_staff=True)
        )
        self.url = reverse("system_diagnostics")

    @patch("support.diagnostics_views.analyze_snapshot")
    @patch("support.diagnostics_views.collect_snapshot", return_value=SNAPSHOT)
    def test_plain_scan_does_not_call_ai(self, collect, analyze):
        self.assertEqual(self.client.post(self.url).status_code, 200)
        analyze.assert_not_called()

    @patch(
        "support.diagnostics_views.analyze_snapshot",
        return_value={"model": "qwen2.5:7b", "summary": "CPU cao", "advice": []},
    )
    @patch("support.diagnostics_views.collect_snapshot", return_value=SNAPSHOT)
    def test_ai_result(self, collect, analyze):
        self.assertContains(
            self.client.post(self.url, {"action": "analyze"}), "CPU cao"
        )
        analyze.assert_called_once()

    @patch(
        "support.diagnostics_views.analyze_snapshot",
        side_effect=BackendUnavailable("offline"),
    )
    @patch("support.diagnostics_views.collect_snapshot", return_value=SNAPSHOT)
    def test_fallback(self, collect, analyze):
        response = self.client.post(self.url, {"action": "analyze"})
        self.assertContains(response, "Hướng dẫn dự phòng")
        self.assertContains(response, "Vượt ngưỡng cảnh báo")

    @patch("support.diagnostics_views.analyze_snapshot")
    def test_remote_post_denied(self, analyze):
        self.assertEqual(
            self.client.post(
                self.url, {"action": "analyze"}, REMOTE_ADDR="192.0.2.1"
            ).status_code,
            403,
        )
        analyze.assert_not_called()
