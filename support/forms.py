from io import BytesIO
from PIL import Image, ImageOps, UnidentifiedImageError
from django import forms
from django.core.files.base import ContentFile
from .models import Device, Incident, ProgressNote


class DeviceForm(forms.ModelForm):
    class Meta:
        model = Device
        fields = ["name", "model", "operating_system"]


class IncidentForm(forms.ModelForm):
    class Meta:
        model = Incident
        fields = ["device", "title", "description", "image", "danger"]
        widgets = {
            "description": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Ví dụ: Máy đã vào Windows, quạt vẫn chạy nhưng màn hình đen. Lỗi bắt đầu từ sáng nay.",
                }
            )
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["device"].queryset = Device.objects.filter(owner=user)
        self.fields["image"].help_text = (
            "Tùy chọn: JPEG/PNG, tối đa 5 MB và 16 triệu pixel. Cắt/che thông tin cá nhân trước khi gửi. Bản này chưa đọc nội dung ảnh."
        )

    def clean_description(self):
        value = self.cleaned_data["description"].strip()
        if len(value) < 15:
            raise forms.ValidationError("Vui lòng mô tả ít nhất 15 ký tự.")
        return value

    def clean_image(self):
        value = self.cleaned_data.get("image")
        if not value:
            return value
        if value.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Ảnh vượt quá 5 MB.")
        try:
            value.seek(0)
            with Image.open(value) as img:
                if (
                    img.format not in ("JPEG", "PNG")
                    or img.width * img.height > 16_000_000
                ):
                    raise forms.ValidationError(
                        "Chỉ nhận JPEG/PNG, tối đa 16 triệu pixel."
                    )
                img.load()
                # Lưu lại ảnh sạch metadata EXIF; không giữ tên tệp do người dùng cung cấp.
                rgb = ImageOps.exif_transpose(img).convert("RGB")
                rgb.thumbnail((2000, 2000))
                out = BytesIO()
                rgb.save(out, format="JPEG", quality=88)
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
            raise forms.ValidationError("Không đọc được ảnh này.")
        return ContentFile(out.getvalue(), name="incident.jpg")


class NoteForm(forms.ModelForm):
    class Meta:
        model = ProgressNote
        fields = ["content"]
        widgets = {"content": forms.Textarea(attrs={"rows": 3})}


class StatusForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.danger:
            self.fields["status"].choices = [("expert", "Cần kỹ thuật viên")]

    def clean_status(self):
        value = self.cleaned_data["status"]
        if self.instance.danger and value != "expert":
            raise forms.ValidationError(
                "Phiên có dấu hiệu nguy hiểm cần giữ trạng thái Cần kỹ thuật viên. Hãy tạo phiên mới sau khi đã được kiểm tra an toàn."
            )
        return value

    class Meta:
        model = Incident
        fields = ["status"]
        labels = {"status": "Kết quả xử lý"}
