import os

from django.core.management.base import BaseCommand

from operations.models import Device, Rule


class Command(BaseCommand):
    help = "Create a demo device and example rules"

    def handle(self, *args, **options):
        key = os.getenv("DEMO_DEVICE_KEY", "demo-device-key-001")
        device, _ = Device.objects.get_or_create(
            device_id="DEVICE-001",
            defaults={"name": "Boiler Sensor", "location": "Plant A", "api_key": key},
        )
        rules = [
            ("High temperature", "threshold",
             {"event_type": "temperature_reading", "field": "temperature", "operator": ">", "value": 80}),
            ("Door opened", "event_type", {"event_type": "door_open"}),
            ("Device silent", "silence", {"seconds": 60}),
        ]
        for name, rule_type, condition in rules:
            Rule.objects.get_or_create(name=name, defaults={"rule_type": rule_type, "condition": condition})
        self.stdout.write(self.style.SUCCESS(f"Device {device.device_id} key: {device.api_key}"))