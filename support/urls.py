from django.urls import path
from . import views

urlpatterns = [
    path("devices/<int:pk>/edit/", views.device_edit, name="device_edit"),
    path("", views.home, name="home"),
    path("accounts/register/", views.register, name="register"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("devices/", views.devices, name="devices"),
    path("incidents/new/", views.create_incident, name="create_incident"),
    path("incidents/<int:pk>/", views.incident, name="incident"),
    path("incidents/<int:pk>/image/", views.incident_image, name="incident_image"),
    path("knowledge/", views.knowledge, name="knowledge"),
]

# System Diagnostics - Giai doan 5.2
from .diagnostics_views import system_diagnostics

urlpatterns += [
    path("system-diagnostics/", system_diagnostics, name="system_diagnostics"),
]

# System Diagnostics History - Giai doan 5.4
from .diagnostics_views import diagnostics_history, diagnostics_detail

urlpatterns += [
    path(
        "system-diagnostics/history/", diagnostics_history, name="diagnostics_history"
    ),
    path(
        "system-diagnostics/history/<int:pk>/",
        diagnostics_detail,
        name="diagnostics_detail",
    ),
]

# Personal Dashboard - Giai doan 7.1
from .overview_views import overview

urlpatterns += [
    path("overview/", overview, name="overview"),
]
