import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from .models import Device, Event, Notification
from .realtime import broadcast
from .rules import check_silence, evaluate_event
from .serializers import DeviceSerializer, NotificationSerializer

logger = logging.getLogger(__name__)
MAX_NOTIFICATION_ATTEMPTS = 5


@shared_task(bind=True, acks_late=True, max_retries=3, default_retry_delay=5)
def process_event(self, event_id):
    try:
        event = Event.objects.select_related("device").get(id=event_id)
    except Event.DoesNotExist:
        logger.error("process_event: event %s not found", event_id)
        return

    try:
        notifications = evaluate_event(event)
    except Exception as exc:
        logger.exception("Event processing failed for %s", event_id)
        raise self.retry(exc=exc)

    Event.objects.filter(pk=event.pk).update(processed=True)
    for n in notifications:
        send_notification.delay(n.id)


@shared_task
def send_notification(notification_id):
    try:
        n = Notification.objects.get(id=notification_id)
    except Notification.DoesNotExist:
        return
    if n.status == "sent":
        return

    n.attempts += 1
    try:
        if settings.NOTIFICATIONS_SIMULATE_FAILURE:
            raise RuntimeError("simulated delivery failure")
        n.status = "sent"  # in-app notification: the saved row is what the dashboard shows
    except Exception:
        logger.error("Notification %s delivery failed (attempt %s)", n.id, n.attempts)
        n.status = "failed" if n.attempts >= MAX_NOTIFICATION_ATTEMPTS else "pending"
    n.save(update_fields=["status", "attempts"])
    broadcast("notification", NotificationSerializer(n).data)


@shared_task
def periodic_checks():
    now = timezone.now()

    # 1. mark devices offline if quiet for 60s
    for d in Device.objects.filter(status="online", last_seen__lt=now - timedelta(seconds=60)):
        d.status = "offline"
        d.save(update_fields=["status"])
        broadcast("device", DeviceSerializer(d).data)

    # 2. silence rules
    for n in check_silence():
        send_notification.delay(n.id)

    # 3. retry pending notifications
    for n in Notification.objects.filter(status="pending", attempts__lt=MAX_NOTIFICATION_ATTEMPTS):
        send_notification.delay(n.id)

    # 4. re-queue events saved but never processed (e.g. Redis was down)
    stale = Event.objects.filter(processed=False, received_at__lt=now - timedelta(seconds=30))
    for e in stale[:100]:
        process_event.delay(e.id)