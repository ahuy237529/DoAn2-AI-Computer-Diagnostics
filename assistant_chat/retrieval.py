"""Tìm kiếm từ vựng trên bài đã duyệt; điểm liên quan không phải độ tin cậy chẩn đoán."""

import re, unicodedata
from functools import lru_cache
from urllib.parse import urlsplit
from support.models import Article

STOP = set(
    "toi minh ban cua cho va la thi co khong da dang duoc voi khi trong mot nhung cac nay do de can hay may loi gi nhu the nao roi van sau truoc thu lai ve nhuoc neu o tu tren den lam chi rat".split()
)
FOLLOWUPS = [
    "van loi",
    "van khong duoc",
    "da thu",
    "khong hieu qua",
    "buoc tiep",
    "tiep theo",
    "khong thay doi",
    "chua duoc",
    "duoc roi",
]


def normalize(text):
    text = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def tokens(text):
    return {
        t
        for t in re.findall(r"[a-z0-9_]+", normalize(text))
        if len(t) > 1 and t not in STOP
    }


def query_for(incident, message, prior):
    from .conversation_context import retrieval_query

    return retrieval_query(incident.description, message, prior)


@lru_cache(maxsize=2)
def fitted_index(contents):
    from sklearn.feature_extraction.text import TfidfVectorizer

    vectorizer = TfidfVectorizer(preprocessor=normalize, ngram_range=(1, 2), min_df=1)
    return vectorizer, vectorizer.fit_transform(contents)


def retrieve(query, limit=3):
    articles = list(
        Article.objects.filter(published=True).select_related("category").order_by("pk")
    )
    docs = []
    for article in articles:
        if urlsplit(article.source_url).scheme != "https":
            continue
        steps = [
            s.strip()
            for s in article.steps.splitlines()
            if s.strip() and len(s.strip()) <= 1000
        ][:8]
        questions = [s.strip() for s in article.questions.splitlines() if s.strip()][:4]
        content = " ".join(
            [article.title, article.summary, article.questions, article.steps]
        )
        docs.append(
            {
                "id": f"A{article.pk}",
                "title": article.title,
                "summary": article.summary[:1500],
                "steps": steps,
                "questions": questions,
                "url": article.source_url,
                "reviewed_on": article.reviewed_on.isoformat(),
                "content": content[:16000],
            }
        )
    if not docs or len(tokens(query)) < 2:
        return []
    try:
        vectorizer, matrix = fitted_index(tuple(d["content"] for d in docs))
        scores = (matrix @ vectorizer.transform([query]).T).toarray().ravel()
    except ValueError:
        return []
    ranked = []
    for doc, score in zip(docs, scores):
        overlap = len(tokens(query) & tokens(doc["content"]))
        # Ngưỡng kỹ thuật ban đầu; cần đánh giá/tinh chỉnh bằng bộ kiểm thử riêng.
        if overlap >= 2 and float(score) >= 0.08:
            ranked.append((float(score), doc))
    ranked.sort(key=lambda x: (-x[0], x[1]["id"]))
    result = []
    for score, doc in ranked[:limit]:
        item = {k: v for k, v in doc.items() if k != "content"}
        item["retrieval_score"] = round(score, 6)
        item["step_records"] = [
            {"id": f"{doc['id']}:S{i+1}", "text": s, "source_id": doc["id"]}
            for i, s in enumerate(doc["steps"])
        ]
        result.append(item)
    return result
