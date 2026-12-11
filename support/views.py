from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponseBadRequest
from urllib.parse import urlencode
from .services.triage import normalize
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST
from .models import Device, Incident, Article, Category
from .forms import DeviceForm, IncidentForm, NoteForm, StatusForm
from .services.triage import suggest_category


def home(request):
    return render(
        request,
        "support/home.html",
        {
            "article_count": Article.objects.filter(published=True).count(),
            "category_count": Category.objects.count(),
        },
    )


def register(request):
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("dashboard")
    return render(
        request,
        "support/form.html",
        {"form": form, "title": "Tạo tài khoản", "button": "Đăng ký"},
    )


@login_required
def dashboard(request):
    all_items = Incident.objects.filter(owner=request.user).select_related(
        "device", "category"
    )
    q = request.GET.get("q", "").strip()[:150]
    status = request.GET.get("status", "")
    if status not in dict(Incident.STATUS):
        status = ""
    items = all_items
    if status:
        items = items.filter(status=status)
    if q:
        items = items.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(device__name__icontains=q)
        )
    page = Paginator(items, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "support/dashboard.html",
        {
            "incidents": page,
            "total": all_items.count(),
            "resolved": all_items.filter(status="resolved").count(),
            "open_count": all_items.filter(status="open").count(),
            "expert_count": all_items.filter(status="expert").count(),
            "device_count": Device.objects.filter(owner=request.user).count(),
            "q": q,
            "status": status,
            "statuses": Incident.STATUS,
            "result_count": page.paginator.count,
            "filter_query": urlencode({"q": q, "status": status}),
        },
    )


@login_required
def devices(request):
    form = DeviceForm(request.POST if request.method == "POST" else None)
    next_incident = (
        request.GET.get("next") == "incident" or request.POST.get("next") == "incident"
    )
    if request.method == "POST" and form.is_valid():
        device = form.save(commit=False)
        device.owner = request.user
        device.save()
        messages.success(request, "Đã lưu thiết bị " + device.name + ".")
        if next_incident:
            return redirect(reverse("create_incident") + "?device=" + str(device.pk))
        return redirect("devices")
    return render(
        request,
        "support/devices.html",
        {
            "form": form,
            "devices": Device.objects.filter(owner=request.user).order_by("-pk"),
            "next_incident": next_incident,
        },
    )


@login_required
def device_edit(request, pk):
    device = get_object_or_404(Device, pk=pk, owner=request.user)
    form = DeviceForm(
        request.POST if request.method == "POST" else None, instance=device
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Đã cập nhật thiết bị.")
        return redirect("devices")
    return render(
        request,
        "support/form.html",
        {
            "form": form,
            "title": "Chỉnh sửa thiết bị",
            "button": "Lưu thay đổi",
            "back_url": reverse("devices"),
            "device_form": True,
        },
    )


@login_required
def create_incident(request):
    form = IncidentForm(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        user=request.user,
    )
    has_devices = form.fields["device"].queryset.exists()
    if request.method == "GET":
        selected = (
            form.fields["device"].queryset.filter(pk=request.GET.get("device")).first()
            if request.GET.get("device", "").isdigit()
            else None
        )
        if selected:
            form.initial["device"] = selected.pk
    if request.method == "POST" and form.is_valid():
        incident = form.save(commit=False)
        incident.owner = request.user
        if incident.danger:
            incident.status = "expert"
            incident.triage_reason = "Bạn đã ghi nhận dấu hiệu cần kỹ thuật viên. Dừng tự kiểm tra và liên hệ đơn vị sửa chữa; không tiếp tục sạc hoặc bật thử máy."
        else:
            incident.category, incident.triage_reason = suggest_category(
                incident.description, Category.objects.all()
            )
        incident.save()
        return redirect("incident", pk=incident.pk)
    return render(
        request,
        "support/form.html",
        {
            "form": form,
            "title": "Tạo phiên hỗ trợ",
            "button": "Lưu và tra cứu",
            "upload": True,
            "device_hint": True,
            "has_devices": has_devices,
            "back_url": reverse("dashboard"),
        },
    )


@login_required
def incident(request, pk):
    item = get_object_or_404(
        Incident.objects.select_related("device", "category"), pk=pk, owner=request.user
    )
    note_form = NoteForm()
    status_form = StatusForm(instance=item)
    if request.method == "POST":
        if request.POST.get("action") == "note":
            note_form = NoteForm(request.POST)
            if note_form.is_valid():
                note = note_form.save(commit=False)
                note.incident = item
                note.save()
                messages.success(request, "Đã lưu ghi nhận vào nhật ký.")
                return redirect("incident", pk=pk)
        elif request.POST.get("action") == "status":
            status_form = StatusForm(request.POST, instance=item)
            if status_form.is_valid():
                status_form.save()
                messages.success(request, "Đã cập nhật kết quả xử lý.")
                return redirect("incident", pk=pk)
        else:
            return HttpResponseBadRequest("Thao tác không hợp lệ.")
    articles = (
        Article.objects.filter(
            category=item.category, published=True, source_url__startswith="https://"
        )
        if item.category_id and not item.danger
        else []
    )
    return render(
        request,
        "support/incident.html",
        {
            "item": item,
            "articles": articles,
            "note_form": note_form,
            "status_form": status_form,
        },
    )


@login_required
def incident_image(request, pk):
    item = get_object_or_404(Incident, pk=pk, owner=request.user)
    if not item.image:
        raise Http404
    try:
        response = FileResponse(item.image.open("rb"), content_type="image/jpeg")
    except FileNotFoundError:
        raise Http404
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


def knowledge(request):
    q = request.GET.get("q", "").strip()[:150]
    category = request.GET.get("category", "")
    if not category.isdigit():
        category = ""
    articles = (
        Article.objects.filter(published=True, source_url__startswith="https://")
        .select_related("category")
        .order_by("-reviewed_on", "title")
    )
    if category:
        articles = articles.filter(category_id=category)
    if q:
        terms = normalize(q).split()
        articles = [
            a
            for a in articles
            if all(
                term in normalize(" ".join([a.title, a.summary, a.category.name]))
                for term in terms
            )
        ]
    page = Paginator(articles, 6).get_page(request.GET.get("page"))
    return render(
        request,
        "support/knowledge.html",
        {
            "articles": page,
            "q": q,
            "category": category,
            "categories": Category.objects.all().order_by("name"),
            "result_count": page.paginator.count,
            "filter_query": urlencode({"q": q, "category": category}),
        },
    )
