"""Регистрация моделей из корня репозитория в базе данных.

Нужна после деплоя: на новом окружении БД пустая, а файлы model*.pkl уже лежат
в репозитории. Команда создаёт записи MLModel и активирует лексическую модель.
"""
from __future__ import annotations

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from ml.models import MLModel
from ml.registry import PROJECT_ROOT, load_metrics

MODELS = (
    ("model1.pkl", "ru-lexical", MLModel.Kind.BASELINE, "metrics.json", "1.0"),
    ("model2.pkl", "ru-embeddings", MLModel.Kind.DL, "metrics_embeddings.json", "2.0"),
)


class Command(BaseCommand):
    help = "Регистрирует model*.pkl из корня проекта в БД и активирует baseline"

    def handle(self, *args, **options):
        created = 0
        for filename, name, kind, metrics_file, version in MODELS:
            path = PROJECT_ROOT / filename
            if not path.exists():
                self.stdout.write(self.style.WARNING(f"{filename}: файл не найден, пропуск"))
                continue

            metrics_path = PROJECT_ROOT / metrics_file
            metrics = load_metrics(metrics_path) if metrics_path.exists() else {}

            record, was_created = MLModel.objects.get_or_create(
                name=name,
                version=version,
                defaults={
                    "kind": kind,
                    "metrics": metrics,
                    "threshold": metrics.get("threshold", 0.5),
                    "trained_at": timezone.now(),
                },
            )

            file_missing = not record.file or not record.file.storage.exists(record.file.name)
            if was_created or file_missing:
                record.file.save(filename, ContentFile(path.read_bytes()), save=False)
                record.save()
                created += 1

            self.stdout.write(f"  {name} v{version}: {'создана' if was_created else 'уже есть'}")

        if not MLModel.objects.filter(is_active=True).exists():
            baseline = MLModel.objects.filter(kind=MLModel.Kind.BASELINE).first()
            if baseline:
                baseline.is_active = True
                baseline.save()
                self.stdout.write(f"  активная модель: {baseline.name} v{baseline.version}")

        self.stdout.write(self.style.SUCCESS(f"Готово, обновлено записей: {created}"))
