from django.urls import path
from . import views

urlpatterns = [
    path("ingest/", views.ingest),
    path("devices/", views.DeviceList.as_view()),
    path("events/", views.EventList.as_view()),
    path("rules/", views.RuleListCreate.as_view()),
    path("incidents/", views.IncidentList.as_view()),
    path("incidents/<int:pk>/", views.IncidentUpdate.as_view()),
    path("notifications/", views.NotificationList.as_view()),
    path("stats/", views.stats),
    path("evaluations/", views.EvaluationList.as_view()),
]