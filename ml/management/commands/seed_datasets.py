"""Регистрация встроенных наборов данных (ParaPhraser, MRPC) в БД."""
from django.core.management.base import BaseCommand

from ml.dataset import dataset_summary, load_dataset_by_name
from ml.models import Dataset

BUILTIN = [
    (
        "ru",
        "ParaPhraser (RU)",
        "Русские новостные заголовки: 1 и 0 — пересказ/близкий пересказ, −1 — не пересказ. "
        "Бинарная постановка. Основной набор проекта.",
    ),
    (
        "mrpc",
        "MRPC (EN)",
        "Microsoft Research Paraphrase Corpus (GLUE). Используется как кросс-языковая проверка.",
    ),
]


class Command(BaseCommand):
    help = "Создаёт или обновляет записи встроенных наборов данных"

    def handle(self, *args, **options):
        for slug, name, description in BUILTIN:
            rows = 0
            positive_ratio = None
            try:
                _, splits = load_dataset_by_name(slug)
                summary = dataset_summary(splits)
                rows = sum(item["pairs"] for item in summary)
                total_positive = sum(
                    split.positive_ratio * len(split) for split in splits.values()
                )
                positive_ratio = round(total_positive / rows, 4) if rows else None
            except Exception as exc:  # noqa: BLE001 - данные могут быть не подготовлены
                self.stdout.write(self.style.WARNING(f"{name}: данные не подготовлены ({exc})"))

            dataset, created = Dataset.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "description": description,
                    "source": Dataset.Source.BUILTIN,
                    "rows": rows,
                    "positive_ratio": positive_ratio,
                    "is_active": True,
                },
            )
            action = "создан" if created else "обновлён"
            self.stdout.write(self.style.SUCCESS(f"  {name}: {action}, пар={dataset.rows}"))
