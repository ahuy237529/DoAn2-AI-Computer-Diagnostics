"""Manual review and grouped model evaluation. Run from project scripts directory."""

import argparse
import csv
import hashlib
import json
import random
import shutil
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DRAFT = DATA / "symptoms_draft.jsonl"
REVIEW = DATA / "symptoms_review.csv"
APPROVED = DATA / "symptoms_approved.jsonl"
OUT = ROOT / "ai_models" / "candidate_400"
LABELS = {
    "power": "Nguồn",
    "display": "Hiển thị",
    "stop_error": "Màn hình dừng / mã lỗi",
    "boot": "Khởi động",
    "network": "Mạng",
    "audio": "Âm thanh",
    "performance": "Hiệu năng / nhiệt độ",
    "update": "Cập nhật",
}
FIELDS = [
    "sample_id",
    "scenario_id",
    "family_id",
    "text",
    "label",
    "origin",
    "review_status",
    "reviewer",
    "review_note",
    "reference_url",
]


def read_jsonl(path):
    return [
        json.loads(s)
        for s in path.read_text(encoding="utf-8-sig").splitlines()
        if s.strip()
    ]


def write_jsonl(path, rows):
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8",
    )


def export():
    rows = read_jsonl(DRAFT)
    with REVIEW.open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print("EXPORTED:", len(rows), REVIEW)


def validate(rows):
    ids, texts = set(), set()
    families, scenarios = {}, {}
    for r in rows:
        for k in FIELDS[:7]:
            if not r.get(k, "").strip():
                raise ValueError(f"Missing {k}: {r}")
        if r["label"] not in LABELS:
            raise ValueError(f"Invalid label: {r}")
        if r["review_status"] not in {"pending", "approved", "rejected"}:
            raise ValueError(f"Invalid status: {r}")
        if r["sample_id"] in ids:
            raise ValueError("Duplicate sample ID: " + r["sample_id"])
        ids.add(r["sample_id"])
        if r["review_status"] != "approved":
            continue
        if not r["reviewer"].strip() or not r["review_note"].strip():
            raise ValueError("Missing reviewer/note: " + r["sample_id"])
        text = " ".join(unicodedata.normalize("NFKC", r["text"]).casefold().split())
        if text in texts:
            raise ValueError("Duplicate approved text: " + r["sample_id"])
        texts.add(text)
        for mapping, key, value in [
            (families, r["family_id"], r["label"]),
            (scenarios, r["scenario_id"], r["family_id"]),
        ]:
            if key in mapping and mapping[key] != value:
                raise ValueError("Conflicting group: " + key)
            mapping[key] = value


def finalize():
    with REVIEW.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError(
                "CSV header mismatch; keep original columns and comma delimiter."
            )
        rows = list(reader)
    original = read_jsonl(DRAFT)
    by_id = {r["sample_id"]: r for r in original}
    if len(rows) != len(original) or {r["sample_id"] for r in rows} != set(by_id):
        raise ValueError("Missing or changed sample IDs")
    for r in rows:
        if None in r or any(r[k] is None for k in FIELDS):
            raise ValueError("Malformed CSV row")
        if r["origin"] != by_id[r["sample_id"]]["origin"]:
            raise ValueError("Do not change origin")
    validate(rows)
    print("REVIEW:", dict(Counter(r["review_status"] for r in rows)))
    if any(r["review_status"] == "pending" for r in rows):
        raise ValueError("Finish reviewing all rows first.")
    accepted = [r for r in rows if r["review_status"] == "approved"]
    if not accepted:
        raise ValueError("No approved rows")
    if OUT.exists():
        raise ValueError(
            "Candidate already exists: archive it before changing approved data."
        )
    write_jsonl(APPROVED, accepted)
    print(
        "APPROVED:",
        len(accepted),
        dict(Counter(r["label"] for r in accepted)),
        APPROVED,
    )


def split_groups(rows):
    result = dict(train=[], validation=[], test=[])
    rng = random.Random(42)
    for label in LABELS:
        groups = defaultdict(list)
        for r in rows:
            if r["label"] == label:
                groups[r["family_id"]].append(r)
        keys = sorted(groups)
        if len(keys) < 6:
            raise ValueError(
                f"{label}: need at least 6 approved families; found {len(keys)}"
            )
        n = len(keys)
        hold = max(1, round(n * 0.15))
        total = sum(map(len, groups.values()))
        best = None
        for _ in range(500):
            rng.shuffle(keys)
            parts = [keys[2 * hold :], keys[:hold], keys[hold : 2 * hold]]
            sizes = [sum(len(groups[k]) for k in p) for p in parts]
            score = sum((s / total - t) ** 2 for s, t in zip(sizes, [0.70, 0.15, 0.15]))
            if best is None or score < best[0]:
                best = score, [p[:] for p in parts]
        for name, part in zip(result, best[1]):
            result[name].extend(r for k in part for r in groups[k])
    for a, b in [("train", "validation"), ("train", "test"), ("validation", "test")]:
        for key in ["family_id", "scenario_id"]:
            assert not ({r[key] for r in result[a]} & {r[key] for r in result[b]})
    return result


def train():
    import joblib
    import sklearn
    from importlib.metadata import version
    from sklearn.pipeline import Pipeline
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.svm import LinearSVC
    from sklearn.metrics import (
        accuracy_score,
        f1_score,
        classification_report,
        confusion_matrix,
    )

    rows = read_jsonl(APPROVED)
    validate(rows)
    if any(r["review_status"] != "approved" for r in rows):
        raise ValueError("Only approved rows allowed")
    if OUT.exists():
        raise ValueError(
            "Candidate already exists; do not overwrite the fixed test experiment."
        )
    parts = split_groups(rows)

    def xy(rs):
        return [r["text"] for r in rs], [r["label"] for r in rs]

    def evaluate(model, rs):
        x, y = xy(rs)
        p = model.predict(x)
        labels = list(LABELS)
        return dict(
            accuracy=accuracy_score(y, p),
            macro_f1=f1_score(y, p, labels=labels, average="macro", zero_division=0),
            classification_report=classification_report(
                y, p, labels=labels, output_dict=True, zero_division=0
            ),
            confusion_matrix=confusion_matrix(y, p, labels=labels).tolist(),
            errors=[
                dict(sample_id=r["sample_id"], expected=r["label"], predicted=str(v))
                for r, v in zip(rs, p)
                if r["label"] != v
            ],
        )

    models = {
        "Logistic Regression": LogisticRegression(
            C=3, max_iter=2000, class_weight="balanced", random_state=42
        ),
        "Linear SVM": LinearSVC(C=1, class_weight="balanced", random_state=42),
    }
    pipelines, scores = {}, {}
    for name, model in models.items():
        pipe = Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        strip_accents="unicode", ngram_range=(1, 2), max_features=10000
                    ),
                ),
                ("classifier", model),
            ]
        )
        pipe.fit(*xy(parts["train"]))
        pipelines[name] = pipe
        scores[name] = evaluate(pipe, parts["validation"])
        print(name, "VALIDATION Macro-F1:", round(scores[name]["macro_f1"], 4))
    winner = max(scores, key=lambda k: scores[k]["macro_f1"])
    pipe = pipelines[winner]
    pipe.fit(*xy(parts["train"] + parts["validation"]))
    test = evaluate(pipe, parts["test"])
    OUT.mkdir(parents=True)
    path = OUT / "symptom_classifier_development.joblib"
    joblib.dump(pipe, path)
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    manifest = dict(
        model_role="development_only",
        model_type=winner,
        seed=42,
        data_sha256=digest(APPROVED),
        model_sha256=digest(path),
        samples=len(parts["train"] + parts["validation"]),
        label_mapping=LABELS,
        versions={p: version(p) for p in ["scikit-learn", "numpy", "scipy", "joblib"]},
        limitations=[
            "Reviewed illustrative data is not independent real-world evidence",
            "No calibrated confidence or unknown-class detection",
        ],
        evaluation_file="metrics.json",
        evaluation_applies_to="exported_model_on_heldout_groups",
    )
    report = dict(
        scope="development_only",
        labels=list(LABELS),
        selected_model=winner,
        split_counts={k: len(v) for k, v in parts.items()},
        validation=scores,
        test=test,
    )
    for filename, obj in [
        ("model_manifest.json", manifest),
        ("metrics.json", report),
        (
            "split_manifest.json",
            {
                k: [
                    {
                        f: r[f]
                        for f in ["sample_id", "scenario_id", "family_id", "label"]
                    }
                    for r in v
                ]
                for k, v in parts.items()
            },
        ),
    ]:
        (OUT / filename).write_text(
            json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print("SPLITS:", report["split_counts"])
    print("SELECTED:", winner)
    print("TEST Accuracy:", test["accuracy"], "Macro-F1:", test["macro_f1"])
    print("OUTPUT:", OUT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["export", "finalize", "train"])
    args = parser.parse_args()
    {"export": export, "finalize": finalize, "train": train}[args.action]()
