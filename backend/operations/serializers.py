from rest_framework import serializers
from .models import (Device, Event, Rule, Incident, Notification, RuleEvaluationLog,
)

class IngestEventSerializer(serializers.Serializer):
    """Validates the incoming JSON from a device. Not tied to a model on purpose."""
    device_id = serializers.CharField(max_length=100)
    event_id = serializers.CharField(max_length=100)
    event_type = serializers.CharField(max_length=100)
    timestamp = serializers.DateTimeField()
    payload = serializers.JSONField()

    def validate_payload(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("payload must be a JSON object")
        return value


class DeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        exclude = ["api_key"]  # never expose keys to the dashboard


class EventSerializer(serializers.ModelSerializer):
    device_id = serializers.CharField(source="device.device_id", read_only=True)

    class Meta:
        model = Event
        fields = ["id", "device_id", "event_id", "event_type", "timestamp",
                  "payload", "received_at", "processed"]


class RuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rule
        fields = "__all__"

    def validate_condition(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("condition must be a JSON object")
        return value


class IncidentSerializer(serializers.ModelSerializer):
    device_id = serializers.CharField(source="device.device_id", read_only=True)
    rule_name = serializers.CharField(source="rule.name", read_only=True)
    event_detail = EventSerializer(source="event", read_only=True)  # NEW: the event behind the incident

    class Meta:
        model = Incident
        fields = ["id", "device_id", "rule_name", "event", "event_detail", "title", "status",
                  "occurrence_count", "created_at", "resolved_at"]
        read_only_fields = ["id", "device_id", "rule_name", "event", "title",
                            "occurrence_count", "created_at", "resolved_at"]



class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = "__all__"

class EvaluationSerializer(serializers.ModelSerializer):
    event_ref = serializers.CharField(source="event.event_id", read_only=True)
    rule_name = serializers.CharField(source="rule.name", read_only=True)

    class Meta:
        model = RuleEvaluationLog
        fields = ["id", "event_ref", "rule_name", "matched", "reason", "evaluated_at"]