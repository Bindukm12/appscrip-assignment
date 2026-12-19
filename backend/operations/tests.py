from django.test import TestCase

# Create your tests here.
from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .models import Device, Event, Incident, Notification, Rule, RuleEvaluationLog
from .rules import check_silence, evaluate_event
from .tasks import send_notification

MEMORY_LAYER = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}


@override_settings(CHANNEL_LAYERS=MEMORY_LAYER)
class BaseTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.device = Device.objects.create(
            device_id="DEVICE-001", name="Test", location="Lab", api_key="secret"
        )

    def body(self, event_id="E1", temp=90, ts=None, event_type="temperature_reading"):
        return {
            "device_id": "DEVICE-001", "event_id": event_id, "event_type": event_type,
            "timestamp": (ts or timezone.now()).isoformat(), "payload": {"temperature": temp},
        }

    def send(self, **kwargs):
        with patch("operations.views.process_event"):  # don't need Redis in tests
            return self.client.post("/api/ingest/", self.body(**kwargs), format="json",
                                    HTTP_X_DEVICE_KEY="secret")

    def make_event(self, event_id="E1", temp=90, event_type="temperature_reading"):
        return Event.objects.create(
            device=self.device, event_id=event_id, event_type=event_type,
            timestamp=timezone.now(), payload={"temperature": temp},
        )

    def threshold_rule(self):
        return Rule.objects.create(
            name="High temp", rule_type="threshold",
            condition={"event_type": "temperature_reading", "field": "temperature",
                       "operator": ">", "value": 80},
        )


class IngestTests(BaseTest):
    def test_valid_event_accepted(self):
        r = self.send()
        self.assertEqual(r.status_code, 202)
        self.assertEqual(Event.objects.count(), 1)

    def test_invalid_event_rejected(self):
        data = self.body()
        del data["event_type"]
        r = self.client.post("/api/ingest/", data, format="json", HTTP_X_DEVICE_KEY="secret")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Event.objects.count(), 0)

    def test_wrong_api_key_rejected(self):
        r = self.client.post("/api/ingest/", self.body(), format="json", HTTP_X_DEVICE_KEY="nope")
        self.assertEqual(r.status_code, 401)

    def test_duplicate_event_not_stored_twice(self):
        self.send(event_id="DUP")
        r = self.send(event_id="DUP")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["status"], "duplicate")
        self.assertEqual(Event.objects.filter(event_id="DUP").count(), 1)

    def test_older_event_does_not_move_last_seen_backwards(self):
        newer = timezone.now()
        older = newer - timedelta(minutes=10)
        self.send(event_id="NEW", ts=newer)
        self.send(event_id="OLD", ts=older)
        self.device.refresh_from_db()
        self.assertEqual(self.device.last_seen, newer)
        self.assertEqual(Event.objects.count(), 2)  # old event still stored with its own timestamp


class RuleTests(BaseTest):
    def test_threshold_rule_creates_incident_and_notification(self):
        self.threshold_rule()
        evaluate_event(self.make_event(temp=95))
        self.assertEqual(Incident.objects.count(), 1)
        self.assertEqual(Notification.objects.count(), 1)
        self.assertTrue(RuleEvaluationLog.objects.get().matched)

    def test_threshold_not_matched_is_logged(self):
        self.threshold_rule()
        evaluate_event(self.make_event(temp=70))
        self.assertEqual(Incident.objects.count(), 0)
        self.assertFalse(RuleEvaluationLog.objects.get().matched)

    def test_event_type_rule(self):
        Rule.objects.create(name="Door", rule_type="event_type", condition={"event_type": "door_open"})
        evaluate_event(self.make_event(event_type="door_open"))
        self.assertEqual(Incident.objects.count(), 1)

    def test_silence_rule(self):
        Rule.objects.create(name="Silent", rule_type="silence", condition={"seconds": 60})
        self.device.last_seen = timezone.now() - timedelta(minutes=10)
        self.device.save()
        check_silence()
        check_silence()  # running again must not create a second incident
        self.assertEqual(Incident.objects.count(), 1)

    def test_repeated_match_updates_existing_incident(self):
        self.threshold_rule()
        evaluate_event(self.make_event("E1", 95))
        evaluate_event(self.make_event("E2", 96))
        self.assertEqual(Incident.objects.count(), 1)
        self.assertEqual(Incident.objects.get().occurrence_count, 2)

    def test_reprocessing_same_event_has_no_duplicate_effect(self):
        self.threshold_rule()
        event = self.make_event(temp=95)
        evaluate_event(event)
        evaluate_event(event)  # simulates a Celery retry
        self.assertEqual(RuleEvaluationLog.objects.count(), 1)
        self.assertEqual(Incident.objects.get().occurrence_count, 1)


class IncidentApiTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.threshold_rule()
        evaluate_event(self.make_event(temp=95))
        self.incident = Incident.objects.get()

    def patch_status(self, value):
        return self.client.patch(f"/api/incidents/{self.incident.id}/", {"status": value}, format="json")

    def test_acknowledge(self):
        self.assertEqual(self.patch_status("acknowledged").status_code, 200)
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, "acknowledged")

    def test_resolve_then_new_incident_can_open(self):
        self.patch_status("resolved")
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.status, "resolved")
        self.assertIsNotNone(self.incident.resolved_at)
        evaluate_event(self.make_event("E2", 97))
        self.assertEqual(Incident.objects.count(), 2)


class NotificationTests(BaseTest):
    def test_failed_notification_stays_retryable(self):
        rule = self.threshold_rule()
        incident = Incident.objects.create(device=self.device, rule=rule, title="x", open_key="k")
        n = Notification.objects.create(incident=incident, message="x")

        with override_settings(NOTIFICATIONS_SIMULATE_FAILURE=True):
            send_notification(n.id)
        n.refresh_from_db()
        self.assertEqual((n.status, n.attempts), ("pending", 1))

        send_notification(n.id)  # service recovered
        n.refresh_from_db()
        self.assertEqual(n.status, "sent")
