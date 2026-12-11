from django.core.management.base import BaseCommand, CommandError
from support.models import Article
from assistant_chat.provider import config, available_models, BackendUnavailable
from assistant_chat.retrieval import retrieve


class Command(BaseCommand):
    help = (
        "Kiểm tra tra cứu và cấu hình Ollama; không sinh câu trả lời hoặc tải mô hình."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--query",
            default="Máy đã vào Windows nhưng màn hình đen, vẫn nghe âm thanh.",
        )
        parser.add_argument("--ping", action="store_true")

    def handle(self, *args, **options):
        try:
            mode, model, url = config()
            self.stdout.write(
                "Chế độ: " + mode + " | Model: " + (model or "(chưa đặt)")
            )
            self.stdout.write(
                "Bài đã duyệt: " + str(Article.objects.filter(published=True).count())
            )
            docs = retrieve(options["query"])
            self.stdout.write("Số bài tìm được: " + str(len(docs)))
            for doc in docs:
                self.stdout.write(doc["id"] + " | " + doc["title"] + " | " + doc["url"])
            if options["ping"]:
                names = available_models()
                self.stdout.write(
                    "Ollama local trả về các model: "
                    + (", ".join(names) or "(chưa có model)")
                )
                if model and model not in names:
                    raise CommandError("DOAN2_CHAT_MODEL chưa có trong ollama list.")
            if mode == "search":
                self.stdout.write(
                    "Tra cứu hoạt động độc lập với LLM. Chưa gọi sinh nội dung."
                )
            elif not model:
                self.stdout.write(
                    "Cần chọn model local và đặt DOAN2_CHAT_MODEL trước khi hội thoại bằng LLM."
                )
        except BackendUnavailable as exc:
            raise CommandError(str(exc)) from exc
