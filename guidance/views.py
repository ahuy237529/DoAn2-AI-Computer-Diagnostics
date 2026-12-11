from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseBadRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from support.models import Incident, ProgressNote
from .models import GuidedRun
from .engine import FLOWS, resolve


@login_required
def guided(request, pk):
    item = get_object_or_404(
        Incident.objects.select_related("device", "category"), pk=pk, owner=request.user
    )
    run = GuidedRun.objects.filter(incident=item).first()
    error = ""
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "danger":
            with transaction.atomic():
                item.danger = True
                item.status = "expert"
                item.save(update_fields=["danger", "status"])
                ProgressNote.objects.create(
                    incident=item,
                    content="[Hướng dẫn] Người dùng ghi nhận dấu hiệu nguy hiểm, dừng tự xử lý.",
                )
            return redirect("guided", pk=pk)
        if item.danger:
            return HttpResponseBadRequest(
                "Phiên có dấu hiệu nguy hiểm; đã dừng hướng dẫn."
            )
        if action == "stop":
            with transaction.atomic():
                item.status = "expert"
                item.save(update_fields=["status"])
                GuidedRun.objects.filter(incident=item).delete()
                ProgressNote.objects.create(
                    incident=item,
                    content="[Hướng dẫn] Người dùng chủ động dừng và chọn hỗ trợ chuyên môn.",
                )
            return redirect("incident", pk=pk)
        if action == "start":
            key = request.POST.get("scenario", "")
            if key not in FLOWS:
                return HttpResponseBadRequest("Tình huống không hợp lệ.")
            with transaction.atomic():
                GuidedRun.objects.update_or_create(
                    incident=item,
                    defaults={
                        "scenario": key,
                        "flow_version": FLOWS[key]["version"],
                        "answers": [],
                        "revision": (run.revision + 1 if run else 0),
                    },
                )
                item.status = "open"
                item.save(update_fields=["status"])
                ProgressNote.objects.create(
                    incident=item,
                    content="[Hướng dẫn] Bắt đầu / chọn lại: " + FLOWS[key]["title"],
                )
            return redirect("guided", pk=pk)
        if action == "answer":
            if run is None:
                return HttpResponseBadRequest("Chưa chọn tình huống.")
            try:
                flow, key, node, history = resolve(run)
            except ValueError as exc:
                return HttpResponseBadRequest(str(exc))
            if (
                request.POST.get("run_id") != str(run.pk)
                or request.POST.get("revision") != str(run.revision)
                or request.POST.get("node") != key
            ):
                return HttpResponse(
                    "Trang đã thay đổi. Tải lại trước khi gửi.", status=409
                )
            choice = next(
                (
                    c
                    for c in node["options"]
                    if c["value"] == request.POST.get("choice")
                ),
                None,
            )
            if choice is None:
                return HttpResponseBadRequest("Kết quả không hợp lệ.")
            answers = run.answers + [{"node": key, "choice": choice["value"]}]
            with transaction.atomic():
                updated = GuidedRun.objects.filter(
                    pk=run.pk, revision=run.revision
                ).update(
                    answers=answers,
                    revision=run.revision + 1,
                    updated_at=timezone.now(),
                )
                if updated != 1:
                    return HttpResponse(
                        "Kết quả đã được gửi. Tải lại trang.", status=409
                    )
                ProgressNote.objects.create(
                    incident=item,
                    content="[Hướng dẫn] " + node["title"] + " → " + choice["label"],
                )
                next_node = flow["nodes"][choice["next"]]
                if next_node["kind"] == "terminal":
                    item.status = next_node["status"]
                    item.save(update_fields=["status"])
            return redirect("guided", pk=pk)
        return HttpResponseBadRequest("Thao tác không hợp lệ.")
    flow = node = None
    history = []
    key = ""
    if run:
        try:
            flow, key, node, history = resolve(run)
        except (ValueError, KeyError) as exc:
            error = str(exc)
    hypotheses = []
    if flow and run:
        for visited in [a["node"] for a in run.answers] + [key]:
            for cause in flow["nodes"][visited].get("causes", []):
                if cause not in hypotheses:
                    hypotheses.append(cause)
    choices = [
        {
            "key": k,
            "title": f["title"],
            "suggested": bool(item.category and f["category"] == item.category.name),
        }
        for k, f in FLOWS.items()
    ]
    return render(
        request,
        "guidance/guided.html",
        {
            "item": item,
            "run": run,
            "flow": flow,
            "node": node,
            "node_key": key,
            "history": history,
            "choices": choices,
            "hypotheses": hypotheses,
            "error": error,
        },
    )
