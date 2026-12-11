"""Gợi ý nhóm bằng quy tắc, có chế độ AI thử nghiệm tùy chọn."""

import unicodedata


def normalize(text):
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return " ".join("".join(c for c in text if unicodedata.category(c) != "Mn").split())


def _suggest_by_rules(text, categories):
    text = normalize(text)
    ranked = []
    for category in categories:
        hits = [
            k.strip()
            for k in category.keywords.splitlines()
            if k.strip() and normalize(k.strip()) in text
        ]
        if hits:
            ranked.append((len(hits), category, hits))
    ranked.sort(key=lambda x: x[0], reverse=True)
    if not ranked:
        return (
            None,
            "Chưa tìm thấy cụm từ phù hợp. Cần mô tả thời điểm lỗi, đèn/quạt và thông báo trên màn hình.",
        )
    if len(ranked) > 1 and ranked[0][0] == ranked[1][0]:
        return (
            None,
            "Mô tả có dấu hiệu thuộc nhiều nhóm. Cần bổ sung thông tin, chưa đề xuất một nhóm cụ thể.",
        )
    _, category, hits = ranked[0]
    return (
        category,
        "Đối chiếu cụm từ: "
        + ", ".join(hits)
        + ". Đây là gợi ý tra cứu, chưa xác định nguyên nhân hỏng.",
    )


# DOAN2_AI_STEP4_WRAPPER_V1


def suggest_category(text, categories):
    """Giữ quy tắc cũ khi AI tắt hoặc không nạp được mô hình."""
    import os

    categories = list(categories)
    if os.environ.get("DOAN2_AI_MODE", "off").lower() != "on":
        return _suggest_by_rules(text, categories)
    # Kiểm tra triệu chứng chung chung
    normalized = normalize(text)

    ambiguous_phrases = (
        "khong ro bieu hien",
        "khong ro loi gi",
        "khong biet bi loi gi",
        "khong ro trieu chung",
    )

    if any(p in normalized for p in ambiguous_phrases):
        return None, (
            "Chưa đủ thông tin để chẩn đoán. " "Vui lòng mô tả thêm triệu chứng cụ thể."
        )

    # Kiểm tra trường hợp có nhiều nhóm lỗi
    if categories:
        rule_category, rule_reason = _suggest_by_rules(text, categories)

        if rule_category is None and "thuộc nhiều nhóm" in rule_reason:
            return None, rule_reason
    from .ai_classifier import predict_group, ModelUnavailable, get_bundle

    try:
        label, message = predict_group(text)
    except ModelUnavailable:
        category, reason = _suggest_by_rules(text, categories)
        return (
            category,
            "AI không sẵn sàng; đang dùng quy tắc. Chạy check_ai_model để kiểm tra. "
            + reason,
        )
    if label is None:
        return None, "AI thử nghiệm: " + message + " Chưa đề xuất nhóm cụ thể."
    category = next((item for item in categories if item.name == message), None)
    if category is None:
        return (
            None,
            "AI thử nghiệm đề xuất nhóm "
            + message
            + ", nhưng CSDL chưa có nhóm tương ứng. Chạy seed_data để chuẩn bị nhóm.",
        )
    _, manifest = get_bundle()
    return category, (
        f"AI thử nghiệm ({manifest.get('model_type', 'Machine Learning')}) gợi ý nhóm {message}. "
        f"Mô hình học từ {manifest.get('samples', '?')} mẫu; có thể phân loại sai. "
        "Kết quả chưa xác định nguyên nhân hỏng; bài kiến thức chỉ để tham khảo."
    )
