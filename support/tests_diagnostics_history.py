from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from assistant_chat.provider import BackendUnavailable
from .models import SystemDiagnosticRecord
from .tests_diagnostics_ai import SNAPSHOT


class DiagnosticsHistoryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="history_staff", is_staff=True
        )
        self.client.force_login(self.user)
        self.scan = reverse("system_diagnostics")
        self.history = reverse("diagnostics_history")

    @patch("support.diagnostics_views.collect_snapshot", return_value=SNAPSHOT)
    def test_scan_saved_and_detail(self, collect):
        self.assertContains(self.client.post(self.scan), "Đã lưu lịch sử")
        record = SystemDiagnosticRecord.objects.get(owner=self.user)
        self.assertEqual(record.status, "scan")
        self.assertEqual(record.snapshot["cpu"]["percent"], 95)
        self.assertEqual(record.snapshot["top_memory_processes"], [])
        self.assertContains(self.client.get(self.history), "Xem #")
        self.assertContains(
            self.client.get(reverse("diagnostics_detail", args=[record.pk])),
            "dữ liệu lịch sử",
        )
        collect.assert_called_once()
        self.assertEqual(SystemDiagnosticRecord.objects.count(), 1)

    @patch(
        "support.diagnostics_views.analyze_snapshot",
        return_value={"model": "qwen2.5:7b", "summary": "CPU cao", "advice": []},
    )
    @patch("support.diagnostics_views.collect_snapshot", return_value=SNAPSHOT)
    def test_ai_saved(self, collect, analyze):
        self.client.post(self.scan, {"action": "analyze"})
        record = SystemDiagnosticRecord.objects.get()
        self.assertEqual(record.status, "ai")
        self.assertEqual(record.ai_result["summary"], "CPU cao")
        self.assertContains(
            self.client.get(reverse("diagnostics_detail", args=[record.pk])), "CPU cao"
        )

    @patch(
        "support.diagnostics_views.analyze_snapshot",
        side_effect=BackendUnavailable("offline"),
    )
    @patch("support.diagnostics_views.collect_snapshot", return_value=SNAPSHOT)
    def test_fallback_saved(self, collect, analyze):
        self.client.post(self.scan, {"action": "analyze"})
        record = SystemDiagnosticRecord.objects.get()
        self.assertEqual(record.status, "fallback")
        self.assertEqual(record.ai_result, {})
        self.assertTrue(record.fallback_advice)

    @patch(
        "support.diagnostics_views.collect_snapshot",
        side_effect=RuntimeError("failure"),
    )
    def test_failed_collection_not_saved(self, collect):
        self.assertEqual(self.client.post(self.scan).status_code, 503)
        self.assertFalse(SystemDiagnosticRecord.objects.exists())

    @patch("support.diagnostics_views.collect_snapshot", return_value=SNAPSHOT)
    def test_other_staff_cannot_read(self, collect):
        self.client.post(self.scan)
        record = SystemDiagnosticRecord.objects.get()
        other = get_user_model().objects.create_user(
            username="other_staff", is_staff=True
        )
        self.client.force_login(other)
        self.assertEqual(
            self.client.get(
                reverse("diagnostics_detail", args=[record.pk])
            ).status_code,
            404,
        )
        self.assertContains(self.client.get(self.history), "Chưa có lịch sử kiểm tra")

    def test_remote_denied(self):
        self.assertEqual(
            self.client.get(self.history, REMOTE_ADDR="192.0.2.1").status_code, 403
        )
        self.assertEqual(
            self.client.get(
                reverse("diagnostics_detail", args=[1]), REMOTE_ADDR="192.0.2.1"
            ).status_code,
            403,
        )

    def test_guest_and_nonstaff_denied(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.history).status_code, 302)
        self.user.is_staff = False
        self.user.save()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.history).status_code, 302)
