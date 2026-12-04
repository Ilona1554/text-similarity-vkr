"""Подготовка набора данных MRPC: скачивание и сохранение в репозиторий."""
from django.core.management.base import BaseCommand

from ml.dataset import DEFAULT_DATA_DIR, dataset_summary, load_mrpc


class Command(BaseCommand):
    help = "Скачивает MRPC и сохраняет train/validation/test в data/mrpc/*.csv"

    def add_arguments(self, parser):
        parser.add_argument(
            "--data-dir",
            default=str(DEFAULT_DATA_DIR),
            help="Каталог для CSV (по умолчанию data/mrpc)",
        )

    def handle(self, *args, **options):
        from pathlib import Path

        target = Path(options["data_dir"])
        self.stdout.write(f"Каталог данных: {target}")

        splits = load_mrpc(target)

        for row in dataset_summary(splits):
            self.stdout.write(
                f"  {row['name']:10} пар: {row['pairs']:5}  "
                f"доля пересказов: {row['positive_ratio']:.3f}  "
                f"средняя длина: {row['avg_chars']:.0f} символов"
            )

        total = sum(len(split) for split in splits.values())
        self.stdout.write(self.style.SUCCESS(f"Готово. Всего пар: {total}. Файлы сохранены в {target}."))
