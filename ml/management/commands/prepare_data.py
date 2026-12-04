"""Подготовка наборов данных: ParaPhraser (RU) и MRPC (EN)."""
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from ml.dataset import (
    DEFAULT_DATA_DIR,
    DEFAULT_RU_DIR,
    dataset_summary,
    download_mrpc,
    download_ru_paraphraser,
)


class Command(BaseCommand):
    help = "Скачивает датасет и сохраняет train/validation/test в data/ (CSV)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dataset",
            choices=["ru", "mrpc", "all"],
            default="ru",
            help="ru — ParaPhraser (основной), mrpc — английский, all — оба",
        )

    def handle(self, *args, **options):
        choice = options["dataset"]

        if choice in ("ru", "all"):
            self._report("ParaPhraser (RU)", DEFAULT_RU_DIR, download_ru_paraphraser())
        if choice in ("mrpc", "all"):
            self._report("MRPC (EN)", DEFAULT_DATA_DIR, download_mrpc())

    def _report(self, title: str, target: Path, splits: dict) -> None:
        self.stdout.write(self.style.MIGRATE_HEADING(f"\n{title}"))
        self.stdout.write(f"Каталог: {target}")

        for row in dataset_summary(splits):
            self.stdout.write(
                f"  {row['name']:10} пар: {row['pairs']:5}  "
                f"доля пересказов: {row['positive_ratio']:.3f}  "
                f"средняя длина: {row['avg_chars']:.0f} символов"
            )

        total = sum(len(split) for split in splits.values())
        if total == 0:
            raise CommandError(f"{title}: не удалось подготовить данные")
        self.stdout.write(self.style.SUCCESS(f"  всего пар: {total}"))
