import json
from pathlib import Path
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from sklearn.model_selection import cross_val_predict
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "symptoms_draft.jsonl"

LABELS = [
    "power",
    "display",
    "stop_error",
    "boot",
    "network",
    "audio",
    "performance",
    "update",
]

# 1. Đọc dữ liệu
with DATA_PATH.open("r", encoding="utf-8") as file:
    rows = [json.loads(line) for line in file if line.strip()]

rows = [row for row in rows if row["review_status"] != "rejected"]

X = [row["text"] for row in rows]
y = [row["label"] for row in rows]
groups = [row["family_id"] for row in rows]

print("Tong so mau:", len(rows))
print("Phan bo nhan:", Counter(y))
print("Trang thai:", Counter(row["review_status"] for row in rows))


# 2. Chia dữ liệu theo nhóm tình huống

splits = None
evaluation_method = "two_fold_grouped_demo"

# Thử tìm cách chia phù hợp theo family_id
for seed in range(100):
    cv = StratifiedGroupKFold(n_splits=2, shuffle=True, random_state=seed)

    candidate_splits = list(cv.split(X, y, groups))

    valid = all(
        {y[i] for i in train_index} == set(LABELS)
        and {y[i] for i in test_index} == set(LABELS)
        for train_index, test_index in candidate_splits
    )

    if valid:
        splits = candidate_splits
        print("Chia du lieu theo family thanh cong.")
        print("Random state:", seed)
        break

# Nếu không thể chia theo family, sử dụng
# StratifiedKFold cho thực nghiệm minh họa
if splits is None:
    print("Canh bao: Chua du family de chia nhom.")
    print("Su dung StratifiedKFold cho thu nghiem demo.")

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    splits = list(cv.split(X, y))
    evaluation_method = "five_fold_stratified_demo"

print("So fold:", len(splits))
print("Phuong phap:", evaluation_method)

for fold, (train_index, test_index) in enumerate(splits, 1):
    print(f"Fold {fold}: " f"Train = {len(train_index)}, " f"Test = {len(test_index)}")


# 3. Khởi tạo mô hình
models = {
    "Logistic Regression": LogisticRegression(
        C=3.0, max_iter=2000, class_weight="balanced", random_state=42
    ),
    "Linear SVM": LinearSVC(C=1.0, class_weight="balanced", random_state=42),
}

results = {}

# 4. Huấn luyện và đánh giá
for name, classifier in models.items():

    pipeline = Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    lowercase=True,
                    strip_accents="unicode",
                    ngram_range=(1, 2),
                    max_features=10000,
                ),
            ),
            ("classifier", classifier),
        ]
    )

    predictions = cross_val_predict(pipeline, X, y, cv=splits)

    accuracy = accuracy_score(y, predictions)

    macro_f1 = f1_score(y, predictions, labels=LABELS, average="macro", zero_division=0)

    print("\n" + "=" * 50)
    print("Mo hinh:", name)
    print("Accuracy:", round(accuracy, 4))
    print("Macro-F1:", round(macro_f1, 4))

    print(classification_report(y, predictions, labels=LABELS, zero_division=0))

    results[name] = {
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "classification_report": classification_report(
            y, predictions, labels=LABELS, output_dict=True, zero_division=0
        ),
        "confusion_matrix": confusion_matrix(y, predictions, labels=LABELS).tolist(),
    }

# 5. Lưu kết quả thực nghiệm
output_dir = BASE_DIR / "ai_models" / "experiments"
output_dir.mkdir(parents=True, exist_ok=True)

output_path = output_dir / "comparison_demo.json"

report = {
    "scope": "development_only",
    "evaluation": evaluation_method,
    "sample_count": len(rows),
    "labels": LABELS,
    "results": results,
}

with output_path.open("w", encoding="utf-8") as file:
    json.dump(report, file, ensure_ascii=False, indent=4)

print("\nDa luu ket qua:", output_path)
