import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import (
    BaseCommand,
    CommandError,
)
from django.db import transaction

from support.models import Category, Article


class Command(BaseCommand):
    help = "Dong bo kho kien thuc tu fixture"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Kiem tra va hoan tac thay doi",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        fixture_path = (
            Path(settings.BASE_DIR)
            / "data"
            / "knowledge_fixture.json"
        )

        if not fixture_path.exists():
            raise CommandError("Khong tim thay knowledge_fixture.json")

        with fixture_path.open(
            "r", encoding="utf-8-sig"
        ) as file:
            records = json.load(file)

        category_map = {}

        categories_created = 0
        articles_created = 0

        # Dong bo nhom loi
        for record in records:
            if record["model"].lower() != "support.category":
                continue

            fields = record["fields"].copy()

            key = "slug" if fields.get("slug") else "name"

            if key not in fields:
                raise CommandError("Category missing identifier")

            identifier = fields.pop(key)

            category, created = Category.objects.get_or_create(
                **{key: identifier},
                defaults=fields,
            )

            category_map[record["pk"]] = category

            if created:
                categories_created += 1

        # Dong bo bai viet
        for record in records:
            if record["model"].lower() != "support.article":
                continue

            fields = record["fields"].copy()

            category_pk = fields.pop("category")
            title = fields.pop("title")

            if category_pk not in category_map:
                raise CommandError("Article category not found")

            category = category_map[category_pk]

            article, created = Article.objects.get_or_create(
                category=category,
                title=title,
                defaults=fields,
            )

            if created:
                articles_created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Nhom loi moi: {categories_created}"
            )
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Bai viet moi: {articles_created}"
            )
        )

        self.stdout.write(
            f"Tong nhom loi: {Category.objects.count()}"
        )

        self.stdout.write(
            f"Tong bai viet: {Article.objects.count()}"
        )

        if options["dry_run"]:
            transaction.set_rollback(True)
            self.stdout.write(
                self.style.WARNING(
                    "DRY RUN: Khong luu thay doi."
                )
            )