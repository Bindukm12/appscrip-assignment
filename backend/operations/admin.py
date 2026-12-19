from django.contrib import admin
from .models import Device, Event, Rule, Incident, Notification, RuleEvaluationLog

for m in (Device, Event, Rule, Incident, Notification, RuleEvaluationLog):
    admin.site.register(m)
