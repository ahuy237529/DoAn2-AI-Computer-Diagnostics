"""Activate a locally trained candidate; stop Django before running."""

import os, sys, json, shutil, platform, hashlib
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django

django.setup()
from support.services.ai_classifier import load_bundle, LABEL_NAMES


def main():
    models = ROOT / "ai_models"
    candidate, current = models / "candidate_400", models / "current"
    for name in (
        "metrics.json",
        "model_manifest.json",
        "split_manifest.json",
        "symptom_classifier_development.joblib",
    ):
        if not (candidate / name).is_file():
            raise SystemExit(
                f"Missing {candidate/name}; run review_train.py train first."
            )
    model, manifest = load_bundle(str(candidate))
    metrics = json.loads((candidate / "metrics.json").read_text(encoding="utf-8"))
    approved = ROOT / "data/symptoms_approved.jsonl"
    if hashlib.sha256(approved.read_bytes()).hexdigest() != manifest["data_sha256"]:
        raise SystemExit("Approved dataset does not match model manifest.")
    print("SELECTED:", metrics["selected_model"])
    print("SPLITS:", metrics["split_counts"])
    print("TEST:", metrics["test"]["accuracy"], metrics["test"]["macro_f1"])
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    staging, backup = models / f"staging_{stamp}", models / f"backup_{stamp}"
    # Patch only exact known old messages, never overwrite other custom edits.
    triage = ROOT / "support/services/triage.py"
    command = ROOT / "support/management/commands/check_ai_model.py"
    old_t, old_c = triage.read_text(encoding="utf-8"), command.read_text(
        encoding="utf-8"
    )
    new_t = old_t.replace(
        "from .ai_classifier import predict_group,ModelUnavailable",
        "from .ai_classifier import predict_group,ModelUnavailable,get_bundle",
    )
    start = "    return category,('AI thử nghiệm (TF-IDF + Logistic Regression)"
    if start in new_t:
        pos = new_t.index(start)
        # Original function ends at EOF; refuse unexpected additions.
        end = "Các bài phía dưới được tra theo nhóm, không được AI xác nhận là cách sửa đúng cho máy này.')"
        if not new_t[pos:].rstrip().endswith(end):
            raise SystemExit("triage.py differs from original; manual review needed.")
        new_t = new_t[:pos] + """    _, manifest = get_bundle()
    return category, (f"AI thử nghiệm ({manifest.get('model_type', 'Machine Learning')}) gợi ý nhóm {message}. "
                      f"Mô hình học từ {manifest.get('samples', '?')} mẫu; có thể phân loại sai. "
                      "Kết quả chưa xác định nguyên nhân hỏng; bài kiến thức chỉ để tham khảo.")
"""
    elif "manifest.get(" not in new_t:
        raise SystemExit("triage.py differs from original; manual review needed.")
    old_line = "self.stdout.write('Phạm vi: mô hình phát triển, 40 mẫu minh họa; chưa đánh giá thực tế.')"
    new_c = old_c.replace(
        old_line,
        "self.stdout.write(f\"Mô hình: {manifest.get('model_type', 'Unknown')}; số mẫu huấn luyện: {manifest.get('samples', '?')}\")\n        self.stdout.write('Phạm vi: mô hình phát triển; chưa đánh giá thực tế.')",
    )
    # Python version was not recorded by original training script; do not fabricate it.
    new_c = new_c.replace(
        "manifest['versions']['python']",
        "manifest['versions'].get('python', 'not recorded')",
    )
    compile(new_t, str(triage), "exec")
    compile(new_c, str(command), "exec")
    shutil.copytree(candidate, staging)
    load_bundle(str(staging))
    code_backup = models / f"code_backup_{stamp}"
    code_backup.mkdir()
    shutil.copy2(triage, code_backup / "triage.py")
    shutil.copy2(command, code_backup / "check_ai_model.py")
    moved = activated = False
    try:
        if current.exists():
            current.rename(backup)
            moved = True
        staging.rename(current)
        activated = True
        triage.write_text(new_t, encoding="utf-8")
        command.write_text(new_c, encoding="utf-8")
        load_bundle.cache_clear()
        model, _ = load_bundle(str(current))
        print("SMOKE PREDICTION:", model.predict(["Laptop không nhận sạc"])[0])
    except Exception:
        shutil.copy2(code_backup / "triage.py", triage)
        shutil.copy2(code_backup / "check_ai_model.py", command)
        if activated:
            current.rename(staging)
        if moved:
            backup.rename(current)
        load_bundle.cache_clear()
        raise
    print("MODEL ACTIVATED SUCCESSFULLY")
    print("MODEL BACKUP:", backup if moved else "none")
    print("CODE BACKUP:", code_backup)


if __name__ == "__main__":
    main()
