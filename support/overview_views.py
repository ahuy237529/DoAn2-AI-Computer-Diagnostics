"""Read-only personal overview. No live AI or hardware calls."""

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import Article, Device, Incident
from .diagnostics_models import SystemDiagnosticRecord


@never_cache
@login_required
@require_GET
def overview(request):
    incidents = Incident.objects.filter(owner=request.user)
    counts = dict(incidents.values_list("status").annotate(n=Count("pk")))
    total = sum(counts.values())
    breakdown = [
        {
            "label": label,
            "key": key,
            "count": counts.get(key, 0),
            "percent": round(100 * counts.get(key, 0) / total) if total else 0,
        }
        for key, label in Incident.STATUS
    ]
    local_staff = request.user.is_staff and request.META.get("REMOTE_ADDR") in (
        "127.0.0.1",
        "::1",
    )
    latest = None
    metrics = []
    if local_staff:
        latest = SystemDiagnosticRecord.objects.filter(owner=request.user).first()
        if latest and isinstance(latest.snapshot, dict):
            for key, label in [
                ("cpu", "CPU"),
                ("ram", "RAM"),
                ("disk", "Ổ đĩa"),
                ("battery", "Pin"),
            ]:
                data = latest.snapshot.get(key)
                value = data.get("percent") if isinstance(data, dict) else None
                if (
                    isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and 0 <= value <= 100
                ):
                    metrics.append({"label": label, "value": round(value)})
    return render(
        request,
        "support/overview.html",
        {
            "total": total,
            "open_count": counts.get("open", 0),
            "resolved": counts.get("resolved", 0),
            "device_count": Device.objects.filter(owner=request.user).count(),
            "article_count": Article.objects.filter(
                published=True, source_url__startswith="https://"
            ).count(),
            "breakdown": breakdown,
            "recent": incidents.select_related("device").order_by("-created_at", "-pk")[
                :5
            ],
            "local_staff": local_staff,
            "latest": latest,
            "metrics": metrics,
        },
    )
