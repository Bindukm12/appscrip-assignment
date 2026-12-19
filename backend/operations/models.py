from django.db import models

class Device(models.Model):

    device_id = models.CharField(
        max_length=100,
        unique=True
    )

    name = models.CharField(
        max_length=100
    )

    location = models.CharField(
        max_length=200
    )

    api_key = models.CharField(
        max_length=255
    )

    last_seen = models.DateTimeField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        default='offline'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

class Event(models.Model):

    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE
    )

    event_id = models.CharField(
        max_length=100
    )

    event_type = models.CharField(
        max_length=100
    )

    timestamp = models.DateTimeField()

    payload = models.JSONField()

    received_at = models.DateTimeField(
        auto_now_add=True
    )

    processed = models.BooleanField(
        default=False
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['device', 'event_id'],
                name='unique_device_event'
            )
        ]
class Rule(models.Model):

    RULE_TYPES = [
        ('threshold', 'Threshold'),
        ('event_type', 'Event Type'),
        ('silence', 'Device Silence'),
    ]

    name = models.CharField(
        max_length=100
    )

    rule_type = models.CharField(
        max_length=30,
        choices=RULE_TYPES
    )

    condition = models.JSONField()

    enabled = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

class Incident(models.Model):

    STATUS_CHOICES = [
        ('open', 'Open'),
        ('acknowledged', 'Acknowledged'),
        ('resolved', 'Resolved'),
    ]

    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE
    )

    rule = models.ForeignKey(
        Rule,
        on_delete=models.CASCADE
    )

    event = models.ForeignKey(
        Event,
        on_delete=models.SET_NULL,
        null=True
    )

    title = models.CharField(
        max_length=200
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='open'
    )

    open_key = models.CharField(
        max_length=220,
        unique=True,
        null=True,
        blank=True
    )

    occurrence_count = models.IntegerField(
        default=1
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    resolved_at = models.DateTimeField(
        null=True,
        blank=True
    )

class Notification(models.Model):

    incident = models.ForeignKey(
        Incident,
        on_delete=models.CASCADE
    )

    message = models.TextField()

    status = models.CharField(
        max_length=20,
        default='pending'
    )

    attempts = models.IntegerField(
        default=0
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

class RuleEvaluationLog(models.Model):

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE
    )

    rule = models.ForeignKey(
        Rule,
        on_delete=models.CASCADE
    )

    matched = models.BooleanField()

    reason = models.TextField()

    evaluated_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['event', 'rule'],
                name='unique_event_rule_evaluation'
            )
        ]

 