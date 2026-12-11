"""Bounded, incident-scoped conversation context (stage 6.1)."""

import re
import unicodedata

HISTORY_LIMIT = 8
HISTORY_CHARS = 5200


def plain(text):
    text = unicodedata.normalize("NFD", str(text).casefold().replace("đ", "d"))
    return " ".join(
        re.findall(
            r"[a-z0-9_]+", "".join(c for c in text if unicodedata.category(c) != "Mn")
        )
    )


SHORT = {
    "co",
    "khong",
    "khong ro",
    "roi",
    "chua",
    "duoc",
    "khong duoc",
    "van vay",
    "van loi",
    "chua duoc",
    "duoc roi",
    "ok",
}
CONTINUATION = (
    "van loi",
    "van khong duoc",
    "da thu",
    "khong hieu qua",
    "buoc tiep",
    "tiep theo",
    "khong thay doi",
    "chua duoc",
    "duoc roi",
    "van vay",
    "da lam",
    "van bi",
    "thu roi",
)


def is_followup(text):
    value = plain(text)
    return value in SHORT or any(
        re.search(r"\b" + phrase + r"\b", value) for phrase in CONTINUATION
    )


def retrieval_query(description, message, prior):
    """Use latest substantive user message, not recursively expanded queries."""
    if not is_followup(message):
        return message
    recent = list(prior)[-HISTORY_LIMIT:]
    last = recent[-1] if recent else None
    answer = getattr(last, "answer", {}) or {}
    questions = answer.get("questions", [])
    steps = answer.get("steps", [])
    # A short reply without a previous question or step has no reliable referent.
    if plain(message) in SHORT and not (questions or steps):
        return message
    anchor = next(
        (t.user_text for t in reversed(recent) if not is_followup(t.user_text)),
        description,
    )
    # Previous questions are useful search clues, not confirmed facts.
    question = questions[0][:300] if len(questions) == 1 else ""
    return " ".join(filter(None, [message[:2000], anchor[:2000], question]))[:6000]


def compact_history(prior):
    """Retain newest turns first within a character budget; never infer completion."""
    import json

    result = []
    for turn in reversed(list(prior)[-HISTORY_LIMIT:]):
        answer = turn.answer or {}
        entry = {
            "user": turn.user_text[:650],
            "assistant_summary": str(answer.get("summary", ""))[:400],
            "previous_questions": [
                str(q)[:180] for q in answer.get("questions", [])[:3]
            ],
            "previous_steps": [
                dict(id=s.get("id", ""), text=str(s.get("text", ""))[:220])
                for s in answer.get("steps", [])[:3]
                if isinstance(s, dict)
            ],
            "status": getattr(turn, "status", ""),
        }
        if len(json.dumps([entry] + result, ensure_ascii=False)) > HISTORY_CHARS:
            break
        result.insert(0, entry)
    return result
