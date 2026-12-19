import logging
import operator
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Device, Incident, Notification, Rule, RuleEvaluationLog
from .realtime import broadcast
from .serializers import IncidentSerializer
logger = logging.getLogger(__name__)

OPS = {">": operator.gt, ">=": operator.ge, "<": operator.lt,
       "<=": operator.le, "==": operator.eq}


def check_threshold(rule, event):
    cond = rule.condition
    wanted_type = cond.get("event_type")
    if wanted_type and wanted_type != event.event_type:
        return False, f"event type {event.event_type} is not {wanted_type}"

    field, op, limit = cond.get("field"), cond.get("operator", ">"), cond.get("value")
    if field not in event.payload:
        return False, f"payload has no field '{field}'"
    value = event.payload[field]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False, f"payload field '{field}' is not a number"
    if op not in OPS:
        return False, f"unknown operator '{op}'"

    matched = OPS[op](value, limit)
    return matched, f"{field}={value} {op} {limit} is {matched}"


def check_event_type(rule, event):
    wanted = rule.condition.get("event_type")
    matched = event.event_type == wanted
    return matched, f"event type {event.event_type} vs wanted {wanted}: {matched}"

from .realtime import broadcast
from .serializers import IncidentSerializer
def raise_incident(rule, device, event, title, bump=True):
    """Create an incident, or update the open one for this rule+device."""
    open_key = f"{rule.id}:{device.id}"
    with transaction.atomic():
        incident = Incident.objects.select_for_update().filter(open_key=open_key).first()
        created = False
        if incident is None:
            try:
                with transaction.atomic():
                    incident = Incident.objects.create(
                        device=device, rule=rule, event=event, title=title, open_key=open_key,
                    )
                created = True
            except IntegrityError:
                # another worker created it a moment ago, so use that one
                incident = Incident.objects.select_for_update().get(open_key=open_key)

        notification = None
        if created:
            # outbox: notification saved in the same transaction as the incident
            notification = Notification.objects.create(incident=incident, message=title, status="pending")
            logger.info("Incident created: %s", title)
        elif bump:
            incident.occurrence_count += 1
            if event is not None:
                incident.event = event
            incident.save(update_fields=["occurrence_count", "event"])

        if created or bump:
            transaction.on_commit(lambda: broadcast("incident", IncidentSerializer(incident).data))
        return incident, notification

def evaluate_event(event):
    """Run all enabled event-based rules. Returns notifications that need sending."""
    new_notifications = []
    rules = Rule.objects.filter(enabled=True).exclude(rule_type="silence")

    for rule in rules:
        if rule.rule_type == "threshold":
            matched, reason = check_threshold(rule, event)
        else:
            matched, reason = check_event_type(rule, event)

        with transaction.atomic():
            log, created = RuleEvaluationLog.objects.get_or_create(
                event=event, rule=rule,
                defaults={"matched": matched, "reason": reason},
            )
            if not created:
                continue  # already evaluated (task retry), so no duplicate effects
            if matched:
                logger.info("Rule matched: %s (%s)", rule.name, reason)
                title = f"{rule.name} on {event.device.device_id}"
                _, notification = raise_incident(rule, event.device, event, title)
                if notification:
                    new_notifications.append(notification)
            else:
                logger.info("Rule not matched: %s (%s)", rule.name, reason)
    return new_notifications


def check_silence():
    """Raise incidents for devices that stopped reporting. Returns new notifications."""
    new_notifications = []
    now = timezone.now()
    for rule in Rule.objects.filter(enabled=True, rule_type="silence"):
        seconds = rule.condition.get("seconds", 60)
        cutoff = now - timedelta(seconds=seconds)
        silent = Device.objects.filter(last_seen__isnull=False, last_seen__lt=cutoff)
        for device in silent:
            title = f"{rule.name}: {device.device_id} silent for over {seconds}s"
            # bump=False so we don't count up every 30 seconds
            _, notification = raise_incident(rule, device, None, title, bump=False)
            if notification:
                new_notifications.append(notification)
    return new_notifications