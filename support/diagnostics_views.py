import logging
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponseForbidden
from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db import DatabaseError
from .models import SystemDiagnosticRecord
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from .services.system_diagnostics import collect_snapshot, assess_snapshot

from .services.diagnostics_ai import analyze_snapshot, ADVICE
from assistant_chat.provider import BackendUnavailable, InvalidAnswer

from django.conf import settings
from django.shortcuts import render

logger = logging.getLogger(__name__)


def snapshot_context(snapshot):
    context = {"snapshot": snapshot}
    metrics = []
    for key, label, threshold in [
        ("cpu", "CPU", 90),
        ("ram", "RAM", 85),
        ("disk", "Ổ đĩa", 90),
        ("battery", "Pin", 15),
    ]:
        data = snapshot.get(key)
        if data is None:
            metrics.append({"label": label, "available": False})
            continue
        value = max(0, min(100, float(data["percent"])))
        warning = (
            (value <= threshold and data.get("plugged_in") is False)
            if key == "battery"
            else value >= threshold
        )
        metrics.append(
            {"label": label, "available": True, "percent": value, "warning": warning}
        )
    context["metrics"] = metrics
    context["processes"] = [
        {"name": p["name"], "mb": p["rss_bytes"] / 1024**2}
        for p in snapshot["top_memory_processes"]
    ]
    context["ram_gb"] = snapshot["ram"]["total_bytes"] / 1024**3
    context["ram_available"] = snapshot["ram"]["available_bytes"] / 1024**3
    context["disk_free"] = snapshot["disk"]["free_bytes"] / 1024**3
    context["uptime_hours"] = snapshot["uptime_seconds"] / 3600
    return context


@never_cache
@staff_member_required(login_url="login")
@require_http_methods(["GET", "POST"])
def system_diagnostics(request):
    # This is a local development feature, not remote client telemetry.
    if getattr(settings, "DOAN2_ONLINE_DEMO", False):
        return render(
            request,
            "support/diagnostics_online.html",
        )
    if request.META.get("REMOTE_ADDR") not in ("127.0.0.1", "::1"):
        return HttpResponseForbidden("Chức năng chỉ dành cho máy chủ local.")
    context = {}
    if request.method == "POST":
        try:
            snapshot = collect_snapshot()
            context["snapshot"] = snapshot
            context["findings"] = assess_snapshot(snapshot)
            context.update(snapshot_context(snapshot))
        except Exception:
            logger.exception("Local diagnostics failed")
            return render(
                request,
                "support/system_diagnostics.html",
                {
                    "error": "Không thể thu thập thông số. Vui lòng kiểm tra psutil và thử lại."
                },
                status=503,
            )
        if request.POST.get("action") == "analyze":
            try:
                context["ai_result"] = analyze_snapshot(snapshot, context["findings"])
            except (BackendUnavailable, InvalidAnswer):
                logger.warning("Local diagnostics AI unavailable or invalid")
                context["ai_error"] = (
                    "Chưa nhận được phản hồi AI hợp lệ. Kiểm tra Ollama và thử lại."
                )
                context["fallback_advice"] = [
                    ADVICE[k]
                    for k in dict.fromkeys(
                        [
                            f["component"]
                            for f in context["findings"]
                            if f["component"] in ADVICE
                        ]
                        + ["recheck"]
                    )
                ]
        # Store only what is needed for history; no process names or network counters.
        stored = {
            k: snapshot[k]
            for k in ("captured_at", "cpu", "ram", "battery", "uptime_seconds")
        }
        stored["os"] = {
            k: snapshot["os"][k] for k in ("system", "release", "architecture")
        }
        stored["disk"] = {k: v for k, v in snapshot["disk"].items() if k != "path"}
        stored["disk"]["path"] = "hệ thống"
        stored["top_memory_processes"] = []
        status = (
            "ai"
            if "ai_result" in context
            else "fallback" if "ai_error" in context else "scan"
        )
        try:
            context["saved_record"] = SystemDiagnosticRecord.objects.create(
                owner=request.user,
                status=status,
                snapshot=stored,
                findings=context["findings"],
                ai_result=context.get("ai_result", {}),
                fallback_advice=context.get("fallback_advice", []),
            )
        except DatabaseError:
            logger.exception("Cannot save diagnostics history")
            context["save_error"] = (
                "Không thể lưu lịch sử. Kết quả đo vẫn được hiển thị."
            )
    return render(request, "support/system_diagnostics.html", context)


@never_cache
@staff_member_required(login_url="login")
@require_http_methods(["GET"])
def diagnostics_history(request):
    if request.META.get("REMOTE_ADDR") not in ("127.0.0.1", "::1"):
        return HttpResponseForbidden("Chức năng chỉ dành cho máy chủ local.")
    records = SystemDiagnosticRecord.objects.filter(owner=request.user)
    page = Paginator(records, 20).get_page(request.GET.get("page"))
    return render(request, "support/diagnostics_history.html", {"page_obj": page})


@never_cache
@staff_member_required(login_url="login")
@require_http_methods(["GET"])
def diagnostics_detail(request, pk):
    if request.META.get("REMOTE_ADDR") not in ("127.0.0.1", "::1"):
        return HttpResponseForbidden("Chức năng chỉ dành cho máy chủ local.")
    record = get_object_or_404(SystemDiagnosticRecord, pk=pk, owner=request.user)
    context = snapshot_context(record.snapshot)
    context.update(
        history_record=record,
        findings=record.findings,
        ai_result=record.ai_result,
        fallback_advice=record.fallback_advice,
    )
    if record.status == "fallback":
        context["ai_error"] = "Lần kiểm tra này không nhận được phản hồi AI hợp lệ."
    return render(request, "support/system_diagnostics.html", context)
