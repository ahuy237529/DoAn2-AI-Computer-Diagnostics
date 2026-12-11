from collections import deque
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from support.models import Device, Incident
from .models import GuidedRun
from .engine import FLOWS, resolve


class GuidanceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            "guide_user", password="Test!Guide123"
        )
        self.other = get_user_model().objects.create_user(
            "guide_other", password="Test!Other123"
        )
        self.device = Device.objects.create(owner=self.user, name="Acer Nitro 5")
        self.item = Incident.objects.create(
            owner=self.user,
            device=self.device,
            title="Màn hình đen",
            description="Máy đã vào Windows nhưng màn hình đen, vẫn nghe âm thanh.",
        )
        self.client.force_login(self.user)
        self.url = reverse("guided", args=[self.item.pk])

    def start(self, key="black_screen"):
        return self.client.post(self.url, {"action": "start", "scenario": key})

    def answer(self, value):
        run = GuidedRun.objects.get(incident=self.item)
        flow, key, node, history = resolve(run)
        return self.client.post(
            self.url,
            {
                "action": "answer",
                "run_id": run.pk,
                "revision": run.revision,
                "node": key,
                "choice": value,
            },
        )

    def test_landing_and_link_on_existing_incident(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Chọn tình huống đúng với máy")
        self.assertContains(
            self.client.get(reverse("incident", args=[self.item.pk])),
            "Bắt đầu / tiếp tục hướng dẫn",
        )

    def test_black_screen_branch_and_persisted_history(self):
        self.start()
        self.assertContains(self.client.get(self.url), "Windows + Ctrl + Shift + B")
        self.answer("1")  # failed -> security screen question
        self.assertContains(self.client.get(self.url), "Ctrl + Alt + Delete")
        self.answer("0")  # security screen visible -> explorer
        self.assertContains(self.client.get(self.url), "explorer.exe")
        self.answer("0")  # fixed
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, "resolved")
        self.assertEqual(self.item.notes.count(), 4)
        self.assertContains(self.client.get(self.url), "Bạn xác nhận đã khắc phục")
        self.assertContains(self.client.get(self.url), "Khả năng đang được kiểm tra")

    def test_ownership_for_read_and_write(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.start().status_code, 404)
        self.assertFalse(GuidedRun.objects.exists())

    def test_anonymous_redirect(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_tampered_or_stale_choice_rejected(self):
        self.start()
        run = GuidedRun.objects.get(incident=self.item)
        bad = {
            "action": "answer",
            "run_id": run.pk,
            "revision": run.revision,
            "node": "start",
            "choice": "fake",
        }
        self.assertEqual(self.client.post(self.url, bad).status_code, 400)
        data = dict(bad, choice="1")
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        count = self.item.notes.count()
        self.assertEqual(self.client.post(self.url, data).status_code, 409)
        self.assertEqual(self.item.notes.count(), count)

    def test_new_danger_stops_active_flow(self):
        self.start()
        self.client.post(self.url, {"action": "danger"})
        self.item.refresh_from_db()
        self.assertTrue(self.item.danger)
        self.assertEqual(self.item.status, "expert")
        self.assertNotContains(self.client.get(self.url), "Windows + Ctrl + Shift + B")
        self.assertEqual(self.start().status_code, 400)

    def test_existing_danger_never_offers_actions(self):
        self.item.danger = True
        self.item.save()
        self.assertContains(self.client.get(self.url), "Dừng tự xử lý")
        self.assertEqual(self.start().status_code, 400)

    def test_stop_and_restart_preserve_logs(self):
        self.start()
        self.answer("1")
        self.client.post(self.url, {"action": "stop"})
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, "expert")
        self.assertFalse(GuidedRun.objects.exists())
        self.assertEqual(self.item.notes.count(), 3)
        self.start("wifi")
        self.assertEqual(self.item.notes.count(), 4)

    def test_unknown_scenario_rejected(self):
        self.assertEqual(self.start("anything").status_code, 400)

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(
            client.post(self.url, {"action": "start", "scenario": "wifi"}).status_code,
            403,
        )

    def test_switch_flow_discards_current_answers_only(self):
        self.start()
        self.answer("1")
        old = GuidedRun.objects.get(incident=self.item)
        self.start("audio")
        new = GuidedRun.objects.get(incident=self.item)
        self.assertGreater(new.revision, old.revision)
        self.assertEqual(new.answers, [])
        self.assertEqual(self.item.notes.count(), 3)

    def test_all_reachable_nodes_render_and_accept_edges(self):
        # Breadth-first paths cover every reachable node/choice in all 8 guides.
        for scenario, flow in FLOWS.items():
            todo = deque([(flow["start"], [])])
            paths = {}
            while todo:
                key, path = todo.popleft()
                if key in paths:
                    continue
                paths[key] = path
                for option in flow["nodes"][key]["options"]:
                    todo.append((option["next"], path + [option["value"]]))
            for key, path in paths.items():
                self.start(scenario)
                for value in path:
                    self.assertEqual(self.answer(value).status_code, 302)
                run = GuidedRun.objects.get(incident=self.item)
                self.assertEqual(resolve(run)[1], key)
                self.assertEqual(self.client.get(self.url).status_code, 200)
                if flow["nodes"][key]["kind"] == "terminal":
                    self.item.refresh_from_db()
                    self.assertEqual(self.item.status, flow["nodes"][key]["status"])
