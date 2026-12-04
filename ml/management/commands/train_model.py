"""Обучение модели и сохранение артефактов.

Запуск:
    python main.py train_model                        # RU: лексические признаки → model1.pkl
    python main.py train_model --model-kind embeddings  # RU: + эмбеддинги → model2.pkl
    python main.py train_model --dataset mrpc         # EN: кросс-языковая проверка
"""
from django.core.management.base import BaseCommand, CommandError

from ml.dataset import load_dataset_by_name
from ml.embeddings import MODEL_NAME as EMBEDDING_MODEL
from ml.embeddings import split_cosine
from ml.plots import FIGURES_DIR, save_all_figures
from ml.registry import FEATURES_PATH, PROJECT_ROOT, save_json, save_metrics, save_model
from ml.training import train_baseline


def artifact_paths(dataset: str, kind: str) -> dict[str, str]:
    """Имена файлов артефактов для комбинации «датасет + тип модели»."""
    if dataset == "ru":
        if kind == "lexical":
            return {
                "model": "model1.pkl",
                "metrics": "metrics.json",
                "figures": "ru",
                "features": str(FEATURES_PATH.relative_to(PROJECT_ROOT)),
            }
        return {
            "model": "model2.pkl",
            "metrics": "metrics_embeddings.json",
            "figures": "ru_embeddings",
            "features": "docs/feature_importance_embeddings.json",
        }

    if kind == "lexical":
        return {
            "model": "model1_mrpc.pkl",
            "metrics": "metrics_mrpc.json",
            "figures": "mrpc",
            "features": "docs/feature_importance_mrpc.json",
        }
    return {
        "model": "model2_mrpc.pkl",
        "metrics": "metrics_embeddings_mrpc.json",
        "figures": "mrpc_embeddings",
        "features": "docs/feature_importance_mrpc_embeddings.json",
    }


class Command(BaseCommand):
    help = "Обучает модель схожести пар текстов и сохраняет модель, метрики и графики"

    def add_arguments(self, parser):
        parser.add_argument("--dataset", choices=["ru", "mrpc"], default="ru")
        parser.add_argument("--model-kind", choices=["lexical", "embeddings"], default="lexical")
        parser.add_argument("--no-figures", action="store_true", help="Не строить графики")

    def handle(self, *args, **options):
        dataset_name = options["dataset"]
        kind = options["model_kind"]
        paths = artifact_paths(dataset_name, kind)

        self.stdout.write("Загрузка датасета...")
        try:
            title, splits = load_dataset_by_name(dataset_name)
        except FileNotFoundError as exc:
            raise CommandError(
                f"{exc}\nСначала подготовьте данные: python main.py prepare_data --dataset {dataset_name}"
            ) from exc

        self.stdout.write(
            f"{title}: train={len(splits['train'])}, validation={len(splits['validation'])}, "
            f"test={len(splits['test'])}"
        )

        extra_features = None
        extra_names: tuple[str, ...] = ()
        if kind == "embeddings":
            self.stdout.write(f"Расчёт эмбеддингов ({EMBEDDING_MODEL}) — может занять несколько минут...")
            extra_features = {
                name: split_cosine(split, cache_key=f"{dataset_name}_{name}")
                for name, split in splits.items()
            }
            extra_names = ("embedding_cosine",)

        self.stdout.write("Обучение...")
        try:
            result = train_baseline(
                splits["train"],
                splits["validation"],
                splits["test"],
                extra_features=extra_features,
                extra_names=extra_names,
            )
        except Exception as exc:  # noqa: BLE001 - сообщение для пользователя
            raise CommandError(f"Ошибка обучения: {exc}") from exc

        result.metrics.update(
            {
                "dataset": dataset_name,
                "model_kind": kind,
                "embedding_model": EMBEDDING_MODEL if kind == "embeddings" else None,
            }
        )

        model_path = PROJECT_ROOT / paths["model"]
        metrics_path = PROJECT_ROOT / paths["metrics"]
        features_path = PROJECT_ROOT / paths["features"]

        save_model(result.model, model_path)
        save_metrics(result.metrics, metrics_path)
        save_json({"features": result.feature_importance, "params": result.params}, features_path)

        self._print_metrics(title, kind, result.metrics)

        if not options["no_figures"]:
            paths_built = save_all_figures(
                metrics=result.metrics,
                labels=result.y_true,
                probabilities=result.y_proba,
                feature_importance=result.feature_importance,
                figures_dir=FIGURES_DIR / paths["figures"],
            )
            for path in paths_built:
                self.stdout.write(f"  график: {path.relative_to(PROJECT_ROOT)}")

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Модель: {model_path.name}"))
        self.stdout.write(self.style.SUCCESS(f"Метрики: {metrics_path.name}"))

        if result.metrics["accuracy"] < 0.70:
            self.stdout.write(
                self.style.WARNING(
                    "Accuracy ниже 0.70 — требуется улучшение модели "
                    "(эмбеддинги, ансамбль, настройка порога)."
                )
            )

    def _print_metrics(self, title: str, kind: str, metrics: dict) -> None:
        label = "лексические признаки" if kind == "lexical" else "+ эмбеддинги"
        self.stdout.write("")
        self.stdout.write(self.style.MIGRATE_HEADING(f"Результаты на тесте — {title}, {label}"))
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
        self.stdout.write(f"  Признаков: {metrics['feature_count']}")
