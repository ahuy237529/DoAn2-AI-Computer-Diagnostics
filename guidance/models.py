from django.db import models


class GuidedRun(models.Model):
    incident = models.OneToOneField(
        "support.Incident", on_delete=models.CASCADE, related_name="guided_run"
    )
    scenario = models.CharField(max_length=50)
    flow_version = models.PositiveIntegerField(default=1)
    answers = models.JSONField(default=list)
    revision = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Phiên {self.incident_id}: {self.scenario}"
