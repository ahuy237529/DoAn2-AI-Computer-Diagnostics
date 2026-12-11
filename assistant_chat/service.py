import time, logging, json
from .hybrid_context import category_hint

logger = logging.getLogger(__name__)
from .retrieval import query_for, retrieve
from .provider import config, generate, BackendUnavailable, InvalidAnswer

# DOAN2_DISPLAY_CONTEXT_V1
from .display_context import (
    prepare_display,
    select_display_docs,
    model_context,
    finish_display,
)


def excerpts(docs):
    best = docs[0]
    return {
        "summary": "Tìm được bài đã duyệt liên quan: "
        + best["title"]
        + ". Đây là trích dẫn tra cứu, chưa phải câu trả lời do mô hình ngôn ngữ tạo. Kiểm tra điều kiện áp dụng trước khi làm.",
        "questions": best["questions"][:3],
        "steps": best["step_records"][:3],
        "source_ids": [best["id"]],
        "needs_expert": False,
    }


def respond(turn, incident, prior, snapshot=None):
    start = time.perf_counter()
    display = None
    try:
        if incident.danger:
            turn.status = "blocked"
            turn.answer = {
                "summary": "Phiên có dấu hiệu nguy hiểm. Đã dừng hướng dẫn tự xử lý; cần hỗ trợ chuyên môn.",
                "questions": [],
                "steps": [],
                "source_ids": [],
                "needs_expert": True,
            }
            return
        mode, model, _ = config()
        turn.mode = mode
        turn.model_name = model if mode == "ollama" else ""
        display = prepare_display(incident, turn.user_text, prior)
        turn.retrieval_query = query_for(incident, turn.user_text, prior)
        if display:
            turn.retrieval_query = "Màn hình đen sau khi vào Windows"
        docs = retrieve(turn.retrieval_query)
        docs = select_display_docs(display, docs)
        turn.sources = docs
        if not docs:
            turn.status = "no_sources"
            turn.answer = {
                "summary": "Chưa tìm được bài đã duyệt đủ liên quan. Hãy bổ sung thông báo/mã lỗi, thời điểm phát sinh hoặc chọn luồng hướng dẫn theo tình huống.",
                "questions": ["Biểu hiện cụ thể và thông báo trên màn hình là gì?"],
                "steps": [],
                "source_ids": [],
                "needs_expert": False,
            }
            return
        if mode == "search":
            turn.answer = excerpts(docs)
            turn.status = "search"
            return
        notes = [
            n.content[:2000]
            for n in list(incident.notes.order_by("-created_at")[:3])[::-1]
        ]
        if model_context(display):
            notes.append(model_context(display))
        # Hints never replace retrieval, display coordination or safety checks.
        try:
            hint = category_hint(turn.retrieval_query)
        except Exception:
            logger.exception("Hybrid category hint unavailable")
            hint = None
        hybrid = {}
        if hint:
            hybrid["suggested_category"] = hint
        if snapshot:
            hybrid["system_snapshot"] = snapshot
        if hybrid:
            notes.append("HYBRID_CONTEXT: " + json.dumps(hybrid, ensure_ascii=False))
        try:
            turn.answer = generate(incident, turn.user_text, prior, notes, docs)
            turn.status = "answered"
            if hybrid:
                turn.answer["hybrid_context"] = hybrid
        except (BackendUnavailable, InvalidAnswer) as exc:
            turn.answer = excerpts(docs)
            turn.answer["backend_notice"] = str(exc)
            turn.status = "unavailable"
    except BackendUnavailable as exc:
        turn.status = "unavailable"
        turn.answer = {
            "summary": str(exc),
            "questions": [],
            "steps": [],
            "source_ids": [],
            "needs_expert": False,
        }
    except Exception:
        logger.exception("Không hoàn thành xử lý hội thoại")
        turn.status = "error"
        turn.answer = {
            "summary": "Chưa hoàn thành tra cứu. Chạy check_chat_backend để kiểm tra cấu hình và thư viện.",
            "questions": [],
            "steps": [],
            "source_ids": [],
            "needs_expert": False,
        }
    finally:
        incident.refresh_from_db(fields=["danger"])
        if incident.danger:
            turn.status = "blocked"
            turn.answer = {
                "summary": "Phiên có dấu hiệu nguy hiểm. Đã dừng hướng dẫn tự xử lý; cần hỗ trợ chuyên môn.",
                "questions": [],
                "steps": [],
                "source_ids": [],
                "needs_expert": True,
            }
            turn.sources = []
        else:
            finish_display(turn, display)
        turn.latency_ms = max(0, round((time.perf_counter() - start) * 1000))
        turn.save(
            update_fields=[
                "status",
                "mode",
                "model_name",
                "answer",
                "sources",
                "retrieval_query",
                "latency_ms",
            ]
        )
