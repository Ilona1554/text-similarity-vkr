"""Обучение baseline-модели и сохранение артефактов.

Запуск:
    python main.py train_model
    python main.py train_model --model-name model1 --no-figures
"""
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from ml.dataset import load_mrpc
from ml.plots import save_all_figures
from ml.registry import FEATURES_PATH, METRICS_PATH, PROJECT_ROOT, save_json, save_metrics, save_model
from ml.training import train_baseline


class Command(BaseCommand):
    help = "Обучает baseline (TF-IDF-признаки + логистическая регрессия) и сохраняет модель и метрики"

    def add_arguments(self, parser):
        parser.add_argument("--model-name", default="model1", help="Имя файла модели без расширения")
        parser.add_argument("--no-figures", action="store_true", help="Не строить графики")

    def handle(self, *args, **options):
        self.stdout.write("Загрузка датасета...")
        splits = load_mrpc()

        self.stdout.write(
            f"train={len(splits['train'])}, validation={len(splits['validation'])}, "
            f"test={len(splits['test'])}"
        )
        self.stdout.write("Расчёт признаков и обучение (может занять 1–3 минуты)...")

        try:
            result = train_baseline(splits["train"], splits["validation"], splits["test"])
        except Exception as exc:  # noqa: BLE001 - сообщение для пользователя
            raise CommandError(f"Ошибка обучения: {exc}") from exc

        model_path = PROJECT_ROOT / f"{options['model_name']}.pkl"
        save_model(result.model, model_path)
        save_metrics(result.metrics, METRICS_PATH)
        save_json(
            {"features": result.feature_importance, "params": result.params},
            FEATURES_PATH,
        )

        metrics = result.metrics
        self.stdout.write("")
        self.stdout.write(self.style.MIGRATE_HEADING("Результаты на тестовой выборке"))
        self.stdout.write(f"  Accuracy : {metrics['accuracy']:.4f}")
        self.stdout.write(f"  Precision: {metrics['precision']:.4f}")
        self.stdout.write(f"  Recall   : {metrics['recall']:.4f}")
        self.stdout.write(f"  F1       : {metrics['f1']:.4f}")
        self.stdout.write(f"  ROC-AUC  : {metrics['roc_auc']:.4f}")
        self.stdout.write(f"  Порог    : {metrics['threshold']:.2f}")
        self.stdout.write(
            f"  CV (train, {metrics['cv_folds']} фолдов): "
            f"{metrics['cv_mean']:.4f} ± {metrics['cv_std']:.4f}"
        )
        self.stdout.write(f"  Лучший C : {metrics['c_value']}")

        if not options["no_figures"]:
            paths = save_all_figures(
                metrics=metrics,
                labels=result.y_true,
                probabilities=result.y_proba,
                feature_importance=result.feature_importance,
            )
            for path in paths:
                self.stdout.write(f"  график: {path.relative_to(PROJECT_ROOT)}")

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Модель сохранена: {model_path.name}"))
        self.stdout.write(self.style.SUCCESS(f"Метрики сохранены: {METRICS_PATH.name}"))

        if metrics["accuracy"] < 0.70:
            self.stdout.write(
                self.style.WARNING(
                    "Accuracy ниже 0.70 — требуется улучшение модели "
                    "(эмбеддинги, ансамбль, настройка порога)."
                )
            )
