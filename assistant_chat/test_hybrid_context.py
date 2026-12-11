from unittest import TestCase
from types import SimpleNamespace
from .hybrid_context import minimal_metrics, local_staff


class HybridContextTests(TestCase):
    def test_only_allowed_metrics(self):
        self.assertEqual(
            minimal_metrics(
                {
                    "cpu": {"percent": 42, "name": "secret"},
                    "disk": {"percent": 91, "path": "secret"},
                    "network": {"percent": 50},
                }
            ),
            {"cpu": {"percent": 42}, "disk": {"percent": 91}},
        )

    def test_invalid_values(self):
        self.assertEqual(
            minimal_metrics(
                {
                    "cpu": {"percent": True},
                    "ram": {"percent": float("nan")},
                    "disk": {"percent": 101},
                    "battery": None,
                }
            ),
            {},
        )

    def test_battery(self):
        self.assertEqual(
            minimal_metrics({"battery": {"percent": 9.23, "plugged_in": False}}),
            {"battery": {"percent": 9.2, "plugged_in": False}},
        )

    def test_local_staff_only(self):
        for staff, ip, expected in [
            (True, "127.0.0.1", True),
            (True, "::1", True),
            (False, "127.0.0.1", False),
            (True, "192.168.1.2", False),
        ]:
            request = SimpleNamespace(
                user=SimpleNamespace(is_authenticated=True, is_staff=staff),
                META={"REMOTE_ADDR": ip},
            )
            self.assertEqual(local_staff(request), expected)
