from django.contrib import admin
from .models import GuidedRun


@admin.register(GuidedRun)
class GuidedRunAdmin(admin.ModelAdmin):
    list_display = ["incident", "scenario", "revision", "updated_at"]
    readonly_fields = [
        "incident",
        "scenario",
        "flow_version",
        "answers",
        "revision",
        "updated_at",
    ]

    def has_add_permission(self, request):
        return False
