from django.core.management.base import BaseCommand, CommandError
from support.services.ai_classifier import get_bundle, predict_group, ModelUnavailable
import os, platform


class Command(BaseCommand):
    help = "Kiểm tra mô hình, thư viện và thử suy luận; không sửa CSDL."

    def add_arguments(self, parser):
        parser.add_argument(
            "--text",
            default="Máy đã vào Windows nhưng màn hình đen, vẫn nghe âm thanh.",
        )

    def handle(self, *args, **options):
        try:
            model, manifest = get_bundle()
            label, message = predict_group(options["text"])
        except ModelUnavailable as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(
            self.style.SUCCESS("Mô hình sẵn sàng. SHA256 và phiên bản thư viện khớp.")
        )
        self.stdout.write(
            "Python local: "
            + platform.python_version()
            + "; Python train: "
            + manifest["versions"].get("python", "not recorded")
        )
        self.stdout.write("DOAN2_AI_MODE=" + os.environ.get("DOAN2_AI_MODE", "off"))
        self.stdout.write("Câu thử: " + options["text"])
        self.stdout.write("Kết quả: " + str(label) + " | " + message)
        self.stdout.write(
            f"Mô hình: {manifest.get('model_type', 'Unknown')}; số mẫu huấn luyện: {manifest.get('samples', '?')}"
        )
        self.stdout.write("Phạm vi: mô hình phát triển; chưa đánh giá thực tế.")
