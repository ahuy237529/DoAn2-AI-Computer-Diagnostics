from django.contrib import admin
from .models import ChatTurn


@admin.register(ChatTurn)
class ChatTurnAdmin(admin.ModelAdmin):
    list_display = [
        "incident",
        "status",
        "mode",
        "model_name",
        "latency_ms",
        "created_at",
    ]
    list_filter = ["status", "mode"]
    readonly_fields = [
        "incident",
        "request_id",
        "user_text",
        "status",
        "mode",
        "model_name",
        "answer",
        "sources",
        "retrieval_query",
        "latency_ms",
        "created_at",
    ]

    def has_add_permission(self, request):
        return False
