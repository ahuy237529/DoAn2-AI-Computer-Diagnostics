"""Optional, bounded context for the existing RAG pipeline."""

import math
from datetime import timedelta

MAX_AGE = timedelta(minutes=30)


def minimal_metrics(snapshot):
    result = {}
    if not isinstance(snapshot, dict):
        return result
    for key in ("cpu", "ram", "disk", "battery"):
        item = snapshot.get(key)
        if not isinstance(item, dict):
            continue
        value = item.get("percent")
        if type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 100:
            result[key] = {"percent": round(value, 1)}
            if key == "battery" and type(item.get("plugged_in")) is bool:
                result[key]["plugged_in"] = item["plugged_in"]
    return result


def local_staff(request):
    return bool(
        request.user.is_authenticated
        and request.user.is_staff
        and request.META.get("REMOTE_ADDR") in ("127.0.0.1", "::1")
    )


def latest_snapshot(request):
    """Only an explicitly selected local staff request may call this function."""
    if not local_staff(request):
        return None
    from django.utils import timezone
    from support.models import SystemDiagnosticRecord

    now = timezone.now()
    record = (
        SystemDiagnosticRecord.objects.filter(
            owner=request.user, created_at__gte=now - MAX_AGE, created_at__lte=now
        )
        .order_by("-created_at", "-pk")
        .first()
    )
    if record is None:
        return None
    metrics = minimal_metrics(record.snapshot)
    if not metrics:
        return None
    return {
        "record_id": record.pk,
        "recorded_at": record.created_at.isoformat(),
        "scope": "backend_host_user_confirmed_same_device",
        "metrics": metrics,
    }


def category_hint(query):
    from support.models import Category
    from support.services.triage import suggest_category

    category, _ = suggest_category(query, Category.objects.all())
    return category.name if category else None
