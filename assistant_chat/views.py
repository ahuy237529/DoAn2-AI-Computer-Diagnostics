import uuid
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import HttpResponse, HttpResponseForbidden
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from support.models import Incident, ProgressNote
from .models import ChatTurn
from .forms import ChatForm
from .service import respond
from .conversation_context import HISTORY_LIMIT
from .hybrid_context import local_staff, latest_snapshot
from .provider import config, BackendUnavailable


@login_required
def chat(request, pk):
    item = get_object_or_404(
        Incident.objects.select_related("device", "category"), pk=pk, owner=request.user
    )
    first_turn = not ChatTurn.objects.filter(incident=item).exists()
    form = ChatForm(
        initial={
            "request_id": uuid.uuid4(),
            "message": item.description[:2000] if first_turn else "",
        }
    )
    if request.method == "POST":
        form = ChatForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            snapshot = None
            if request.POST.get("attach_snapshot") == "on" and not (
                data["danger"] or item.danger
            ):
                if not local_staff(request):
                    return HttpResponseForbidden(
                        "Không được phép đính kèm thông số máy chủ."
                    )
                snapshot = latest_snapshot(request)
                if snapshot is None:
                    form.add_error(
                        None,
                        "Chưa có bản đo của bạn trong 30 phút gần nhất. Hãy kiểm tra máy tính lại hoặc bỏ chọn đính kèm.",
                    )
                    return render(
                        request,
                        "assistant_chat/chat.html",
                        {
                            "item": item,
                            "form": form,
                            "turns": [],
                            "can_attach_snapshot": True,
                        },
                    )
            with transaction.atomic():
                turn, created = ChatTurn.objects.get_or_create(
                    incident=item,
                    request_id=data["request_id"],
                    defaults={"user_text": data["message"]},
                )
                if not created and turn.user_text != data["message"]:
                    return HttpResponse(
                        "Mã yêu cầu đã dùng cho nội dung khác. Tải lại trang.",
                        status=409,
                    )
                if data["danger"] and not item.danger:
                    item.danger = True
                    item.status = "expert"
                    item.save(update_fields=["danger", "status"])
                    ProgressNote.objects.create(
                        incident=item,
                        content="[Hội thoại] Người dùng ghi nhận dấu hiệu nguy hiểm, dừng tự xử lý.",
                    )
            if created:
                prior = list(
                    ChatTurn.objects.filter(incident=item)
                    .exclude(pk=turn.pk)
                    .filter(
                        status__in=["answered", "search", "unavailable", "no_sources"]
                    )
                    .order_by("-pk")[:HISTORY_LIMIT]
                )[::-1]
                respond(turn, item, prior, snapshot=snapshot)
            return redirect(reverse("chat", args=[pk]) + "#latest-turn")
    page = Paginator(
        ChatTurn.objects.filter(incident=item).order_by("-pk"), 10
    ).get_page(request.GET.get("page"))
    turns = list(page.object_list)[::-1]
    for turn in turns:
        allowed = set(turn.answer.get("source_ids", []))
        turn.display_sources = [d for d in turn.sources if d["id"] in allowed]
        if item.danger and turn.status != "blocked":
            turn.answer = {
                "summary": "Đã dừng hiển thị hướng dẫn của lượt trước vì phiên hiện có dấu hiệu nguy hiểm. Cần hỗ trợ chuyên môn.",
                "questions": [],
                "steps": [],
                "needs_expert": True,
            }
            turn.display_sources = []
    try:
        mode, model, _ = config()
        config_error = ""
    except BackendUnavailable as exc:
        mode = "search"
        model = ""
        config_error = str(exc)
    return render(
        request,
        "assistant_chat/chat.html",
        {
            "item": item,
            "form": form,
            "turns": turns,
            "page": page,
            "mode": mode,
            "model": model,
            "config_error": config_error,
            "can_attach_snapshot": local_staff(request),
        },
    )
