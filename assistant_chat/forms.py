from django import forms


class ChatForm(forms.Form):
    message = forms.CharField(
        label="Mô tả hoặc câu hỏi tiếp theo",
        min_length=2,
        max_length=2000,
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "placeholder": "Ví dụ: Máy đã vào Windows nhưng màn hình đen. Tôi đã thử khởi tạo lại hiển thị nhưng chưa được.",
            }
        ),
    )
    request_id = forms.UUIDField(widget=forms.HiddenInput)
    danger = forms.BooleanField(
        required=False,
        label="Tôi ghi nhận có khói, mùi cháy hoặc pin phồng — dừng hướng dẫn",
    )
