from django.db import models


class ChatTurn(models.Model):
    incident = models.ForeignKey(
        "support.Incident", on_delete=models.CASCADE, related_name="chat_turns"
    )
    request_id = models.UUIDField()
    user_text = models.TextField()
    status = models.CharField(max_length=25, default="pending")
    mode = models.CharField(max_length=20, default="search")
    model_name = models.CharField(max_length=150, blank=True)
    answer = models.JSONField(default=dict)
    sources = models.JSONField(default=list)
    retrieval_query = models.TextField(blank=True)
    latency_ms = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["incident", "request_id"], name="chat_unique_incident_request"
            )
        ]
