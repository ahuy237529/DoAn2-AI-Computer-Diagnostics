from django.conf import settings
from django.db import models


class SystemDiagnosticRecord(models.Model):
    STATUS = [
        ("scan", "Kiểm tra thông số"),
        ("ai", "AI thành công"),
        ("fallback", "Hướng dẫn dự phòng"),
    ]
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="system_diagnostic_records",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=12, choices=STATUS)
    snapshot = models.JSONField()
    findings = models.JSONField(default=list)
    ai_result = models.JSONField(default=dict, blank=True)
    fallback_advice = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["owner", "-created_at"])]
