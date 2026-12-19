import logging
import secrets

import redis
from django.conf import settings
from django.db import IntegrityError, connection, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import Device, Event, Rule, Incident, Notification, RuleEvaluationLog
from .realtime import broadcast
from .serializers import (
    IngestEventSerializer, DeviceSerializer, EventSerializer, RuleSerializer,
    IncidentSerializer, NotificationSerializer, EvaluationSerializer,
)
from .tasks import process_event

logger = logging.getLogger(__name__)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def ingest(request):
    # 1. validate the shape of the request
    serializer = IngestEventSerializer(data=request.data)
    if not serializer.is_valid():
        logger.warning("Event validation failed: %s", serializer.errors)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    data = serializer.validated_data

    # 2. authenticate the device
    api_key = request.headers.get("X-Device-Key", "")
    try:
        device = Device.objects.get(device_id=data["device_id"])
    except Device.DoesNotExist:
        logger.warning("Unknown device: %s", data["device_id"])
        return Response({"error": "unknown device"}, status=status.HTTP_401_UNAUTHORIZED)
    if not secrets.compare_digest(device.api_key, api_key):
        logger.warning("Bad API key for device %s", device.device_id)
        return Response({"error": "invalid api key"}, status=status.HTTP_401_UNAUTHORIZED)

    # 3. store; the DB unique constraint is what catches duplicates
    try:
        with transaction.atomic():
            event = Event.objects.create(
                device=device,
                event_id=data["event_id"],
                event_type=data["event_type"],
                timestamp=data["timestamp"],
                payload=data["payload"],
            )
    except IntegrityError:
        logger.info("Duplicate event %s from %s", data["event_id"], device.device_id)
        return Response({"status": "duplicate"}, status=status.HTTP_200_OK)

    logger.info("Event received %s from %s", event.event_id, device.device_id)

    # 4. last_seen only moves forward (old buffered events can't push it back)
    Device.objects.filter(pk=device.pk).filter(
        Q(last_seen__isnull=True) | Q(last_seen__lt=event.timestamp)
    ).update(last_seen=event.timestamp)
    Device.objects.filter(pk=device.pk).update(status="online")
    device.refresh_from_db()
    broadcast("event", EventSerializer(event).data)
    broadcast("device", DeviceSerializer(device).data)

    # 5. queue background processing; don't fail the request if Redis is down
    try:
        process_event.delay(event.id)
    except Exception:
        logger.exception("Could not queue event %s; it stays unprocessed", event.id)

    return Response({"status": "accepted", "id": event.id}, status=status.HTTP_202_ACCEPTED)


class DeviceList(generics.ListAPIView):
    queryset = Device.objects.all().order_by("device_id")
    serializer_class = DeviceSerializer


class EventList(generics.ListAPIView):
    serializer_class = EventSerializer

    def get_queryset(self):
        return Event.objects.select_related("device").order_by("-timestamp")[:50]


class RuleListCreate(generics.ListCreateAPIView):
    queryset = Rule.objects.all().order_by("-created_at")
    serializer_class = RuleSerializer


class IncidentList(generics.ListAPIView):
    queryset = Incident.objects.select_related("device", "rule", "event").order_by("-created_at")
    serializer_class = IncidentSerializer


class IncidentUpdate(generics.RetrieveUpdateAPIView):
    queryset = Incident.objects.select_related("device", "rule", "event")
    serializer_class = IncidentSerializer
    http_method_names = ["get", "patch"]

    def perform_update(self, serializer):
        new_status = serializer.validated_data.get("status")
        if new_status == "resolved":
            # clearing open_key lets the same rule+device open a fresh incident later
            serializer.save(resolved_at=timezone.now(), open_key=None)
        else:
            serializer.save()
        logger.info("Incident %s set to %s", serializer.instance.id, new_status)
        broadcast("incident", IncidentSerializer(serializer.instance).data)


class NotificationList(generics.ListAPIView):
    queryset = Notification.objects.order_by("-created_at")[:50]
    serializer_class = NotificationSerializer


class EvaluationList(generics.ListAPIView):
    serializer_class = EvaluationSerializer

    def get_queryset(self):
        qs = RuleEvaluationLog.objects.select_related("rule", "event").order_by("-evaluated_at")
        event = self.request.query_params.get("event")
        if event:
            qs = qs.filter(event_id=event)
        return qs[:100]


@api_view(["GET"])
def stats(request):
    return Response({
        "total_devices": Device.objects.count(),
        "online_devices": Device.objects.filter(status="online").count(),
        "total_events": Event.objects.count(),
        "open_incidents": Incident.objects.exclude(status="resolved").count(),
    })


def health(request):
    checks = {}
    try:
        connection.ensure_connection()
        checks["database"] = "ok"
    except Exception as exc:
        checks["database"] = f"error: {exc}"
    try:
        redis.Redis.from_url(settings.REDIS_URL).ping()
        checks["redis"] = "ok"
    except Exception as exc:
        checks["redis"] = f"error: {exc}"

    healthy = all(v == "ok" for v in checks.values())
    return JsonResponse(
        {"status": "ok" if healthy else "degraded", "checks": checks},
        status=200 if healthy else 503,
    )