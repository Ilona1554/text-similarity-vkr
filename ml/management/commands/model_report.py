"""Сводная таблица сравнения версий модели (для раздела «улучшение модели»).

Запуск: python main.py model_report
Результат: docs/model_comparison.json и таблица в консоли.
"""
from django.core.management.base import BaseCommand

from ml.registry import PROJECT_ROOT, load_metrics, save_json

SOURCES = [
    ("v1 — лексические признаки (RU)", "metrics.json"),
    ("v2 — лексические + эмбеддинги (RU)", "metrics_embeddings.json"),
    ("контроль: лексические (EN, MRPC)", "metrics_mrpc.json"),
    ("контроль: + эмбеддинги (EN, MRPC)", "metrics_embeddings_mrpc.json"),
]


class Command(BaseCommand):
    help = "Собирает таблицу метрик всех обученных версий модели"

    def handle(self, *args, **options):
        rows: list[dict] = []

        for label, filename in SOURCES:
            metrics = load_metrics(PROJECT_ROOT / filename)
            if not metrics:
                continue
            rows.append(
                {
                    "version": label,
                    "dataset": metrics.get("dataset", "—"),
                    "accuracy": metrics.get("accuracy"),
                    "precision": metrics.get("precision"),
                    "recall": metrics.get("recall"),
                    "f1": metrics.get("f1"),
                    "roc_auc": metrics.get("roc_auc"),
                    "threshold": metrics.get("threshold"),
                    "cv_mean": metrics.get("cv_mean"),
                    "cv_std": metrics.get("cv_std"),
                    "feature_count": metrics.get("feature_count"),
                    "params": {"C": metrics.get("c_value")},
                }
            )

        if not rows:
            self.stdout.write(self.style.WARNING(
                "Метрики не найдены. Сначала обучите модель: python main.py train_model"
            ))
            return

        path = save_json({"rows": rows}, PROJECT_ROOT / "docs" / "model_comparison.json")

        header = f"{'Версия':42} {'Acc':>6} {'F1':>6} {'AUC':>6} {'CV':>6} {'Призн.':>7}"
        self.stdout.write(header)
        self.stdout.write("-" * len(header))
        for row in rows:
            self.stdout.write(
                f"{row['version']:42} "
                f"{row['accuracy']:6.4f} {row['f1']:6.4f} {row['roc_auc']:6.4f} "
                f"{(row['cv_mean'] or 0):6.4f} {row['feature_count'] or 0:7}"
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Таблица сохранена: {path.relative_to(PROJECT_ROOT)}"))
