"""Local Ollama analysis of a minimal, read-only diagnostics snapshot."""

import json
from assistant_chat import provider

ADVICE = {
    "cpu": "Mở Task Manager để xem mức sử dụng CPU; đo lại khi máy ở trạng thái nghỉ.",
    "ram": "Kiểm tra ứng dụng chiếm nhiều RAM trong Task Manager; lưu công việc trước khi đóng ứng dụng không cần thiết.",
    "disk": "Kiểm tra dung lượng trống trong Settings > System > Storage; sao lưu trước khi dọn dữ liệu.",
    "battery": "Cắm bộ sạc phù hợp nếu thiết bị và bộ sạc không có dấu hiệu bất thường.",
    "recheck": "Đo lại thông số ở nhiều thời điểm để xác định tình trạng có kéo dài hay không.",
}

SYSTEM = (
    "Bạn là trợ lý hỗ trợ máy tính bằng tiếng Việt. Chỉ nhận xét các số liệu được cung cấp. "
    "Một lần đo không đủ để kết luận hỏng linh kiện. Không viết lệnh, URL, thao tác sửa chữa "
    "hay yêu cầu thông tin cá nhân. summary chỉ mô tả và giải thích thông số, không đưa hướng xử lý mới. "
    "Chọn tối đa ba advice_ids từ danh sách cho phép. Trả JSON theo schema."
)


def analyze_snapshot(snapshot, findings):
    mode, model, _ = provider.config()
    if mode != "ollama" or not model:
        raise provider.BackendUnavailable(
            "Chế độ Ollama chưa được bật hoặc chưa có model."
        )
    # Explicit allowlist: do not send process names, paths, network data or identifiers.
    data = {
        key: (
            {"percent": snapshot[key]["percent"]}
            if snapshot.get(key) is not None
            else None
        )
        for key in ("cpu", "ram", "disk", "battery")
    }
    if data["battery"] is not None:
        data["battery"]["plugged_in"] = snapshot["battery"].get("plugged_in")
    allowed = {f["component"] for f in findings if f["component"] in ADVICE} | {
        "recheck"
    }
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "summary": {"type": "string"},
            "advice_ids": {
                "type": "array",
                "maxItems": 3,
                "items": {"type": "string", "enum": sorted(allowed)},
            },
        },
        "required": ["summary", "advice_ids"],
    }
    payload = {
        "model": model,
        "stream": False,
        "format": schema,
        "keep_alive": "10m",
        "options": {"temperature": 0.1, "num_predict": 512, "num_ctx": 4096},
        "messages": [
            {"role": "system", "content": SYSTEM},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "metrics": data,
                        "warnings": sorted(allowed - {"recheck"}),
                        "allowed_advice": {k: ADVICE[k] for k in sorted(allowed)},
                    },
                    ensure_ascii=False,
                ),
            },
        ],
    }
    response = provider.request_json("/api/chat", payload)
    try:
        if response.get("done") is not True or response.get("done_reason") == "length":
            raise ValueError("incomplete")
        raw = json.loads(response["message"]["content"])
        if not isinstance(raw, dict) or set(raw) != {"summary", "advice_ids"}:
            raise ValueError("schema")
        summary, ids = raw["summary"], raw["advice_ids"]
        if (
            not isinstance(summary, str)
            or not summary.strip()
            or len(summary) > 1200
            or "http" in summary.lower()
        ):
            raise ValueError("summary")
        if (
            not isinstance(ids, list)
            or len(ids) > 3
            or any(not isinstance(x, str) or x not in allowed for x in ids)
        ):
            raise ValueError("advice")
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise provider.InvalidAnswer(
            "Phản hồi AI không hợp lệ hoặc chưa hoàn chỉnh."
        ) from exc
    return {
        "model": model,
        "summary": summary.strip(),
        "advice": [ADVICE[x] for x in dict.fromkeys(ids)],
    }
