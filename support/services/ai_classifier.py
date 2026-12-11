"""Suy luận mô hình phát triển; không coi điểm mô hình là độ chắc chắn hỏng máy."""

import hashlib
import json
from functools import lru_cache
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
from django.conf import settings

LABEL_NAMES = {
    "power": "Nguồn",
    "display": "Hiển thị",
    "stop_error": "Màn hình dừng / mã lỗi",
    "boot": "Khởi động",
    "network": "Mạng",
    "audio": "Âm thanh",
    "performance": "Hiệu năng / nhiệt độ",
    "update": "Cập nhật",
}


class ModelUnavailable(RuntimeError):
    pass


@lru_cache(maxsize=1)
def load_bundle(directory):
    directory = Path(directory)
    model_path = directory / "symptom_classifier_development.joblib"
    try:
        manifest = json.loads(
            (directory / "model_manifest.json").read_text(encoding="utf-8")
        )
        if (
            manifest.get("label_mapping") != LABEL_NAMES
            or manifest.get("model_role") != "development_only"
        ):
            raise ModelUnavailable(
                "Manifest không khớp gói mô hình phát triển đã hỗ trợ."
            )
        for package in ["scikit-learn", "numpy", "scipy", "joblib"]:
            expected = manifest["versions"][package]
            try:
                actual = version(package)
            except PackageNotFoundError:
                raise ModelUnavailable(
                    f"Thiếu thư viện {package}. Cài requirements.txt trong thư mục dự án."
                )
            if actual != expected:
                raise ModelUnavailable(
                    f"{package}: cần {expected}, đang có {actual}. Cài requirements.txt trong thư mục dự án."
                )
        digest = hashlib.sha256(model_path.read_bytes()).hexdigest()
        if digest != manifest.get("model_sha256"):
            raise ModelUnavailable(
                "Tệp mô hình không khớp SHA256 trong manifest. Chép lại gói đã kiểm tra."
            )
        # Chỉ nạp mô hình do chính người dùng đã train và cung cấp trong gói đã kiểm tra.
        import joblib

        model = joblib.load(model_path)
        if set(model.classes_) != set(LABEL_NAMES):
            raise ModelUnavailable("Danh sách nhãn mô hình không khớp.")
        if not {"tfidf", "classifier"}.issubset(model.named_steps):
            raise ModelUnavailable("Pipeline không đúng cấu trúc mong đợi.")
        return model, manifest
    except ModelUnavailable:
        raise
    except Exception as exc:
        raise ModelUnavailable(
            f"Không đọc được mô hình/manifest ({type(exc).__name__}). Chạy check_ai_model để kiểm tra."
        ) from exc


def get_bundle():
    return load_bundle(str(Path(settings.BASE_DIR) / "ai_models/current"))


def predict_group(text):
    if not isinstance(text, str) or len(text.strip()) < 15:
        return None, "Cần mô tả thêm triệu chứng để thử phân loại."
    model, manifest = get_bundle()
    features = model.named_steps["tfidf"].transform([text.strip()])
    if features.nnz == 0:
        return (
            None,
            "Không có đặc trưng từ vựng phù hợp. Hãy mô tả lại thông báo và biểu hiện.",
        )
    label = str(model.predict([text.strip()])[0])
    return label, manifest["label_mapping"][label]
