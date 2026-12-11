"""Bổ sung bài nháp, không sửa bài cũ hoặc tự đánh dấu đã duyệt."""

import json
from pathlib import Path
from datetime import date
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from django.db import transaction
from support.models import Category, Article


class Command(BaseCommand):
    help = "Nhập kho kiến thức nháp từ JSON, không nhận định dạng fixture loaddata."

    def add_arguments(self, parser):
        parser.add_argument("--file", default="data/knowledge_drafts.json")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        try:
            rows = json.loads(Path(options["file"]).read_text(encoding="utf-8-sig"))
            if not isinstance(rows, list) or not rows:
                raise ValueError("Cần danh sách bài viết không rỗng.")
            seen = set()
            for row in rows:
                if not isinstance(row, dict):
                    raise ValueError("Mỗi bài phải là một object.")
                for key in (
                    "category",
                    "title",
                    "summary",
                    "questions",
                    "steps",
                    "source_url",
                    "reviewed_on",
                ):
                    if not isinstance(row.get(key), str) or not row[key].strip():
                        raise ValueError("Thiếu trường văn bản: " + key)
                if (
                    len(row["title"]) > 200
                    or len(row["category"]) > 100
                    or len(row["source_url"]) > 500
                ):
                    raise ValueError("Tiêu đề, nhóm hoặc URL quá dài.")
                URLValidator(schemes=["https"])(row["source_url"])
                date.fromisoformat(row["reviewed_on"])
                if row["title"] in seen:
                    raise ValueError("Trùng tiêu đề trong tệp.")
                seen.add(row["title"])
        except (OSError, ValueError, ValidationError) as exc:
            raise CommandError("Tệp không hợp lệ: " + str(exc)) from exc
        if options["dry_run"]:
            self.stdout.write(f"Hợp lệ: {len(rows)} bài. Chưa ghi dữ liệu.")
            return
        created = 0
        with transaction.atomic():
            for row in rows:
                category, _ = Category.objects.get_or_create(name=row["category"])
                defaults = {
                    k: row[k]
                    for k in (
                        "summary",
                        "questions",
                        "steps",
                        "source_url",
                        "reviewed_on",
                    )
                }
                defaults.update(category=category, published=False)
                _, is_new = Article.objects.get_or_create(
                    title=row["title"], defaults=defaults
                )
                created += is_new
        self.stdout.write(
            self.style.SUCCESS(
                f"Thêm {created} bài nháp; bỏ qua {len(rows)-created} bài đã có. Duyệt trong /admin/."
            )
        )
