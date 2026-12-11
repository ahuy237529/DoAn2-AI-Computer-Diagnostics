import uuid
from django import forms
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from support.forms import IncidentForm
from support.models import Incident, Category, Device
from support.services.triage import suggest_category
from .models import ChatTurn
from .service import respond

TOPICS = [
    ("Màn hình đen", "Máy tính đã lên nguồn nhưng màn hình không hiển thị."),
    ("Mất Wi-Fi", "Máy tính không kết nối được Wi-Fi."),
    ("Máy chạy chậm", "Máy tính chạy chậm khi mở nhiều ứng dụng."),
    ("Lỗi cập nhật", "Windows Update báo lỗi khi cài đặt bản cập nhật."),
]


class QuickChatForm(forms.Form):
    device = forms.ModelChoiceField(
        queryset=Device.objects.none(), label="Thiết bị đang gặp lỗi"
    )
    message = forms.CharField(
        label="Câu hỏi của bạn",
        min_length=15,
        max_length=2000,
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "placeholder": "Nhập triệu chứng hoặc câu hỏi về máy tính...",
                "aria-label": "Câu hỏi của bạn",
            }
        ),
    )
    danger = forms.BooleanField(
        required=False, label="Có pin phồng, khói, mùi cháy hoặc chất lỏng vào máy"
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["device"].queryset = Device.objects.filter(owner=user).order_by(
            "pk"
        )
        devices = list(self.fields["device"].queryset[:2])
        if len(devices) == 1:
            self.fields["device"].initial = devices[0].pk


@login_required
@require_http_methods(["GET", "POST"])
def chatbot_home(request):
    quick_form = QuickChatForm(
        request.POST if request.method == "POST" else None, user=request.user
    )
    if request.method == "POST" and quick_form.is_valid():
        data = quick_form.cleaned_data
        text = data["message"]
        title = " ".join(text.split())[:157] + (
            "…" if len(" ".join(text.split())) > 157 else ""
        )
        with transaction.atomic():
            item = Incident(
                owner=request.user,
                device=data["device"],
                title=title,
                description=text,
                danger=data["danger"],
            )
            if item.danger:
                item.status = "expert"
                item.triage_reason = (
                    "Có dấu hiệu nguy hiểm. Dừng tự kiểm tra và liên hệ kỹ thuật viên."
                )
            else:
                item.category, item.triage_reason = suggest_category(
                    text, Category.objects.all()
                )
            item.save()
            turn = ChatTurn.objects.create(
                incident=item, request_id=uuid.uuid4(), user_text=text
            )
        respond(turn, item, [], snapshot=None)
        return redirect(reverse("chat", args=[item.pk]) + "#latest-turn")
    sessions = (
        Incident.objects.filter(owner=request.user)
        .select_related("device")
        .order_by("-created_at", "-pk")
    )
    page = Paginator(sessions, 20).get_page(request.GET.get("page"))
    return render(
        request,
        "assistant_chat/workspace.html",
        {
            "page": page,
            "quick_form": quick_form,
            "topics": TOPICS,
            "has_devices": quick_form.fields["device"].queryset.exists(),
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def chatbot_new(request):
    form = IncidentForm(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        user=request.user,
    )
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.owner = request.user
        if item.danger:
            item.status = "expert"
            item.triage_reason = (
                "Có dấu hiệu nguy hiểm. Dừng tự kiểm tra và liên hệ kỹ thuật viên."
            )
        else:
            item.category, item.triage_reason = suggest_category(
                item.description, Category.objects.all()
            )
        item.save()
        return redirect("chat", pk=item.pk)
    return render(
        request,
        "assistant_chat/workspace.html",
        {"form": form, "has_devices": form.fields["device"].queryset.exists()},
    )
