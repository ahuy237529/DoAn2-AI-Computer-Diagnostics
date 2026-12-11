from django.conf import settings
from django.db import models
import uuid


def incident_image_path(instance, filename):
    return f"incidents/{uuid.uuid4().hex}.jpg"


class Device(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField("Tên thiết bị", max_length=100)
    model = models.CharField("Hãng / model", max_length=120, blank=True)
    operating_system = models.CharField(
        "Hệ điều hành", max_length=80, default="Windows 11"
    )

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField("Nhóm lỗi", max_length=100, unique=True)
    keywords = models.TextField("Cụm từ khóa, mỗi dòng một cụm", blank=True)

    def __str__(self):
        return self.name


class Article(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    title = models.CharField("Tiêu đề", max_length=200)
    summary = models.TextField("Phạm vi / điều kiện áp dụng")
    questions = models.TextField("Câu hỏi làm rõ, mỗi dòng một câu")
    steps = models.TextField("Các bước kiểm tra, mỗi dòng một bước")
    source_url = models.URLField("Nguồn tham khảo", max_length=500)
    reviewed_on = models.DateField("Ngày đối chiếu nguồn")
    published = models.BooleanField("Đã duyệt", default=False)

    def __str__(self):
        return self.title


class Incident(models.Model):
    STATUS = [
        ("open", "Đang tìm hiểu"),
        ("resolved", "Đã khắc phục"),
        ("expert", "Cần kỹ thuật viên"),
    ]
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    device = models.ForeignKey(Device, on_delete=models.PROTECT)
    title = models.CharField("Tiêu đề sự cố", max_length=160)
    description = models.TextField("Mô tả triệu chứng", max_length=5000)
    image = models.ImageField("Ảnh sự cố", upload_to=incident_image_path, blank=True)
    danger = models.BooleanField(
        "Có dấu hiệu pin phồng, khói, mùi cháy hoặc chất lỏng vào máy", default=False
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True
    )
    triage_reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class ProgressNote(models.Model):
    incident = models.ForeignKey(
        Incident, on_delete=models.CASCADE, related_name="notes"
    )
    content = models.TextField(
        "Thông tin bổ sung / bước đã thử và kết quả", max_length=3000
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


# System Diagnostics History - Giai doan 5.4
from .diagnostics_models import SystemDiagnosticRecord
