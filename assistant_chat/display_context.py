"""Điều phối có giới hạn cho màn hình đen; không phải bộ hiểu ngôn ngữ tổng quát."""

import re, json
from .retrieval import normalize

SOURCE = "https://support.microsoft.com/en-us/windows/hardware/display-graphics/troubleshooting-blank-screens-in-windows"
FIELDS = [
    "black_screen",
    "windows_started",
    "audio_present",
    "reset_tried",
    "security_visible",
    "explorer_tried",
    "output_tried",
    "restored",
    "cannot_continue",
]


def plain(text):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", normalize(text)).split())


def read_facts(text, state):
    text = plain(text)
    if re.search(r"\bman hinh (van )?den\b", text) and not re.search(
        r"\b(khong phai|khong bi|khong con) man hinh den\b", text
    ):
        state["black_screen"] = True
    if re.search(r"\b(khong phai|khong bi) man hinh den\b", text):
        state["black_screen"] = False
    if re.search(r"\b(da vao|vao duoc|da dang nhap|dang nhap duoc) windows\b", text):
        state["windows_started"] = True
    if re.search(
        r"\b(chua vao|khong vao duoc|chua dang nhap|khong dang nhap duoc) windows\b",
        text,
    ):
        state["windows_started"] = False
    if re.search(
        r"\b(van nghe (duoc )?(am thanh|tieng)|van co (am thanh|tieng)|am thanh van (co|hoat dong))\b",
        text,
    ):
        state["audio_present"] = True
    if re.search(
        r"\b(khong (con )?nghe (duoc )?(am thanh|tieng)|khong co am thanh|mat am thanh)\b",
        text,
    ):
        state["audio_present"] = False
    reset = "windows ctrl shift b" in text or "khoi tao lai hien thi" in text
    if reset and re.search(r"\b(da thu|da nhan|da bam|da lam)\b", text):
        state["reset_tried"] = True
    if reset and re.search(r"\b(chua thu|chua nhan|chua bam)\b", text):
        state["reset_tried"] = False
    security = (
        "ctrl alt delete" in text
        or "ctrl alt del" in text
        or "man hinh bao mat" in text
    )
    if security and re.search(r"\b(thay|hien|mo duoc) (menu|man hinh bao mat)\b", text):
        state["security_visible"] = True
    if security and re.search(
        r"\b(khong thay|khong hien|khong mo duoc) (menu|man hinh bao mat)\b", text
    ):
        state["security_visible"] = False
    if "windows explorer" in text or "explorer exe" in text:
        if re.search(r"\b(da thu|da restart|da khoi dong lai|da chay|da lam)\b", text):
            state["explorer_tried"] = True
        if re.search(r"\b(chua thu|chua restart|chua khoi dong lai|chua chay)\b", text):
            state["explorer_tried"] = False
    if "windows p" in text or "che do xuat hinh" in text:
        if re.search(r"\b(da thu|da nhan|da bam|da kiem tra)\b", text):
            state["output_tried"] = True
        if re.search(r"\b(chua thu|chua nhan|chua bam|chua kiem tra)\b", text):
            state["output_tried"] = False
    if re.search(
        r"\b(man hinh da hien lai|da co hinh tro lai|da hien desktop|man hinh tro lai binh thuong)\b",
        text,
    ):
        state["restored"] = True
    if re.search(
        r"\b(van den|van loi|van chua duoc|chua duoc|khong thay doi|van khong co hinh)\b",
        text,
    ):
        state["restored"] = False
    return state


def flow_state(incident, state, previous=None):
    # Có thể tiếp nhận các lựa chọn có cấu trúc của bước 5, nếu cùng tình huống.
    try:
        from guidance.models import GuidedRun

        run = GuidedRun.objects.filter(
            incident=incident, scenario="black_screen", flow_version=1
        ).first()
    except (ImportError, RuntimeError):
        return None
    if not run:
        return None
    signature = f"{run.pk}:{run.revision}:{run.updated_at.isoformat()}"
    if previous and previous.get("guided_revision") == signature:
        return signature
    from guidance.engine import resolve

    try:
        resolve(run)
    except ValueError:
        return signature
    for answer in run.answers:
        key = answer.get("node")
        choice = answer.get("choice")
        if choice == "2":
            state["cannot_continue"] = True
        if key == "start" and choice in ["0", "1"]:
            state["reset_tried"] = True
        if key == "security" and choice in ["0", "1"]:
            state["security_visible"] = choice == "0"
        if key == "explorer" and choice in ["0", "1"]:
            state["explorer_tried"] = True
        if key == "display_mode" and choice in ["0", "1"]:
            state["output_tried"] = True
        if key in ["start", "explorer", "display_mode"] and choice == "0":
            state["restored"] = True
        if key in ["start", "explorer", "display_mode"] and choice == "1":
            state["restored"] = False
    return signature


def prepare_display(incident, message, prior):
    previous = prior[-1].answer.get("display_context") if prior else None
    if not isinstance(previous, dict):
        previous = None
    text = plain(message)
    scope = any(
        t in text
        for t in [
            "man hinh den",
            "ctrl alt del",
            "ctrl alt delete",
            "man hinh bao mat",
            "windows explorer",
            "explorer exe",
            "windows ctrl shift b",
            "windows p",
            "che do xuat hinh",
            "desktop",
            "hien thi",
        ]
    )
    if not scope and any(
        t in text
        for t in [
            "wifi",
            "wi fi",
            "mang internet",
            "ban phim",
            "chuot",
            "may in",
            "pin khong sac",
        ]
    ):
        return None
    follow = previous and (
        any(
            t in text
            for t in [
                "da thu",
                "van loi",
                "chua duoc",
                "van den",
                "khong duoc",
                "van khong",
                "hien lai",
                "da co hinh",
            ]
        )
        or text in ["co", "khong", "khong ro"]
    )
    if not scope and not follow:
        return None
    state = {field: None for field in FIELDS}
    read_facts(incident.description, state)
    for turn in prior:
        read_facts(turn.user_text, state)
    if isinstance(previous, dict):
        for key, value in previous.get("facts", {}).items():
            if key in state and isinstance(value, bool):
                state[key] = value
    guided_revision = flow_state(incident, state, previous)
    # Câu trả lời ngắn chỉ được gắn vào câu hỏi có cấu trúc ở lượt ngay trước.
    if previous and previous.get("stage") == "security" and text in ["co", "khong"]:
        state["security_visible"] = text == "co"
    if previous and previous.get("stage") == "ask_phase" and text in ["co", "khong"]:
        state["windows_started"] = text == "co"
    action_fields = {
        "reset": "reset_tried",
        "explorer": "explorer_tried",
        "display_mode": "output_tried",
    }
    if previous and previous.get("stage") in action_fields:
        if text in ["co", "khong"]:
            state[action_fields[previous["stage"]]] = True
            state["restored"] = text == "co"
        elif re.search(r"\b(da thu|da lam)\b", text) and not re.search(
            r"\b(chua thu|chua lam|khong thuc hien)\b", text
        ):
            state[action_fields[previous["stage"]]] = True
    if previous and text in ["khong ro", "khong thuc hien duoc"]:
        state["cannot_continue"] = True
    read_facts(message, state)
    if state["black_screen"] is not True:
        return None
    if state["restored"] is True:
        stage = "resolved"
    elif state["cannot_continue"] is True:
        stage = "expert"
    elif state["windows_started"] is False:
        stage = "wrong_scope"
    elif state["windows_started"] is None:
        stage = "ask_phase"
    elif state["reset_tried"] is not True:
        stage = "reset"
    elif state["security_visible"] is None:
        stage = "security"
    elif state["security_visible"] and state["explorer_tried"] is not True:
        stage = "explorer"
    elif state["output_tried"] is not True:
        stage = "display_mode"
    else:
        stage = "expert"
    labels = {
        "black_screen": (
            "Phiên ghi nhận triệu chứng màn hình đen.",
            "Người dùng xác nhận không phải màn hình đen.",
        ),
        "windows_started": ("Đã vào hoặc đăng nhập Windows.", "Chưa vào được Windows."),
        "audio_present": (
            "Vẫn nghe được âm thanh.",
            "Người dùng báo không còn âm thanh.",
        ),
        "reset_tried": (
            "Đã thử khởi tạo lại hiển thị.",
            "Chưa thử khởi tạo lại hiển thị.",
        ),
        "security_visible": (
            "Mở được màn hình bảo mật.",
            "Không mở được màn hình bảo mật.",
        ),
        "explorer_tried": (
            "Đã thử khởi động lại Windows Explorer.",
            "Chưa thử Windows Explorer.",
        ),
        "output_tried": (
            "Đã kiểm tra chế độ xuất hình.",
            "Chưa kiểm tra chế độ xuất hình.",
        ),
        "restored": (
            "Người dùng báo hình ảnh đã trở lại.",
            "Người dùng báo tình trạng chưa được khắc phục.",
        ),
        "cannot_continue": (
            "Người dùng báo không chắc hoặc không thực hiện được bước kiểm tra.",
            "",
        ),
    }
    known = [labels[k][0 if v else 1] for k, v in state.items() if isinstance(v, bool)]
    return {
        "facts": state,
        "stage": stage,
        "known": known,
        "guided_revision": guided_revision,
    }


def build_plan(context):
    from guidance.engine import FLOWS

    stage = context["stage"]
    flow = FLOWS["black_screen"]
    questions = []
    steps = []
    if stage == "ask_phase":
        title = "Xác minh giai đoạn mất hình"
        body = "Cần phân biệt mất hình sau đăng nhập và chưa khởi động được."
        questions = ["Máy đã vào hoặc đăng nhập Windows trước khi màn hình đen chưa?"]
    elif stage == "wrong_scope":
        title = "Cần chọn lại tình huống"
        body = "Thông tin mới cho biết máy chưa vào được Windows. Chọn luồng khởi động hoặc ghi nguyên văn thông báo; chưa áp dụng bước xử lý desktop."
        questions = ["Máy có hiện logo hoặc thông báo/mã lỗi nào không?"]
    elif stage == "resolved":
        title = "Ghi nhận hình ảnh đã trở lại"
        body = "Bạn đã báo có hình trở lại. Không cần thử thêm bước sửa; cập nhật trạng thái ở trang phiên và theo dõi nếu lỗi tái diễn."
    elif stage == "expert":
        title = "Các bước kiểm tra cơ bản chưa giải quyết được"
        body = "Cần kỹ thuật viên kiểm tra sâu hơn. Mang theo nhật ký và model máy; chưa đủ căn cứ kết luận màn hình hoặc GPU hỏng."
    else:
        mapping = {
            "reset": "start",
            "security": "security",
            "explorer": "explorer",
            "display_mode": "display_mode",
        }
        node = flow["nodes"][mapping[stage]]
        title = node["title"]
        body = node["body"]
        steps = [{"id": "GDISPLAY:" + stage, "text": body, "source_id": "GDISPLAY"}]
        if stage == "security":
            questions = [
                "Bạn có thấy màn hình bảo mật/menu sau khi nhấn Ctrl + Alt + Delete không?"
            ]
        else:
            questions = ["Sau khi thử bước này, màn hình đã hiển thị trở lại chưa?"]
    doc = {
        "id": "GDISPLAY",
        "title": "Hướng dẫn theo tình huống: " + title,
        "summary": flow["scope"],
        "questions": questions,
        "steps": [s["text"] for s in steps],
        "step_records": steps,
        "url": SOURCE,
        "reviewed_on": "2026-11-19",
        "retrieval_score": None,
        "kind": "curated_guided_scenario",
    }
    context["plan"] = {
        "title": title,
        "body": body,
        "questions": questions,
        "steps": steps,
        "doc": doc,
    }
    return context


def select_display_docs(context, docs):
    if not context:
        return docs
    matching = [d for d in docs if d["url"].rstrip("/") == SOURCE.rstrip("/")]
    if not matching:
        return docs
    build_plan(context)
    return matching[:2] + [context["plan"]["doc"]]


def model_context(context):
    if not context or "plan" not in context:
        return ""
    return json.dumps(
        {
            "thong_tin_da_xac_nhan": context["known"],
            "buoc_tiep_duoc_chon": context["plan"]["title"],
            "chi_hoi": context["plan"]["questions"],
            "luu_y": "Không hỏi lại thông tin đã có. Vẫn nghe âm thanh không phải bằng chứng lỗi âm thanh. Không lặp lại bước đã thử. Không tự kết luận linh kiện hỏng.",
        },
        ensure_ascii=False,
    )


def finish_display(turn, context):
    if (
        not context
        or "plan" not in context
        or turn.status not in ["search", "answered", "unavailable"]
    ):
        return
    if (
        turn.status == "answered"
        and turn.answer.get("needs_expert")
        and context["stage"] not in ["resolved", "wrong_scope"]
    ):
        context["stage"] = "expert"
        build_plan(context)
    plan = context["plan"]
    facts = context["facts"]
    original_sources = list(turn.answer.get("source_ids", []))
    original_docs = list(turn.sources)
    turn.answer["confirmed_facts"] = context["known"]
    turn.answer["display_context"] = {
        "facts": facts,
        "stage": context["stage"],
        "guided_revision": context.get("guided_revision"),
        "version": 1,
    }
    turn.answer["coordination"] = (
        "Bước và câu hỏi được điều phối theo kịch bản hiển thị; AI chỉ diễn giải khi kết nối thành công."
    )
    turn.answer["questions"] = plan["questions"]
    turn.answer["steps"] = plan["steps"]
    turn.answer["source_ids"] = ["GDISPLAY"]
    turn.answer["needs_expert"] = context["stage"] == "expert"
    summary = plain(turn.answer.get("summary", ""))
    contradiction = facts["audio_present"] is True and any(
        t in summary
        for t in ["loi dau ra am thanh", "loi am thanh", "hong loa", "loi loa"]
    )
    if (
        turn.status != "answered"
        or contradiction
        or context["stage"] in ["expert", "resolved", "wrong_scope", "ask_phase"]
    ):
        if turn.status == "answered":
            turn.answer["original_model_summary"] = turn.answer.get("summary", "")
        turn.answer["summary"] = "Bước tiếp theo: " + plan["title"]
        if not plan["steps"]:
            turn.answer["summary"] += " " + plan["body"]
        if contradiction:
            turn.answer["adjustment_notice"] = (
                "Tóm tắt đã được thay bằng thông tin xác nhận vì diễn giải mô hình mâu thuẫn với việc vẫn nghe âm thanh."
            )
    if turn.status == "answered" and "original_model_summary" not in turn.answer:
        used = [
            d
            for d in original_docs
            if d["id"] in original_sources and d["id"] != "GDISPLAY"
        ]
        turn.sources = used + [plan["doc"]]
        turn.answer["source_ids"] = [d["id"] for d in turn.sources]
    else:
        turn.sources = [plan["doc"]]
