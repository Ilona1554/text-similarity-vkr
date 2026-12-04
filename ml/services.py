"""Сервисы ML: обучение в фоне, регистрация модели, инференс."""
from __future__ import annotations

import threading
import traceback
from pathlib import Path

from django.core.files.base import ContentFile
from django.db import close_old_connections
from django.utils import timezone

from ml.dataset import TextPairSplit, load_dataset_by_name, read_csv, split_holdout
from ml.embeddings import pair_cosine, split_cosine
from ml.features import pair_features
from ml.models import Dataset, MLModel, TrainingRun
from ml.registry import PROJECT_ROOT, load_model, save_json, save_metrics, save_model
from ml.training import train_baseline

ROOT_MODEL_FILES = {"lexical": "model1.pkl", "embeddings": "model2.pkl"}
KIND_TO_CHOICE = {"lexical": MLModel.Kind.BASELINE, "embeddings": MLModel.Kind.DL}
METRICS_FILES = {"lexical": "metrics.json", "embeddings": "metrics_embeddings.json"}
FEATURES_FILES = {
    "lexical": "docs/feature_importance.json",
    "embeddings": "docs/feature_importance_embeddings.json",
}


def splits_for_dataset(dataset: Dataset) -> tuple[str, dict[str, TextPairSplit]]:
    """Получить train/validation/test: встроенный набор или загруженный CSV."""
    if dataset.slug:
        return load_dataset_by_name(dataset.slug)

    if not dataset.file:
        raise ValueError("У загруженного набора отсутствует файл")

    split = read_csv(Path(dataset.file.path))
    if len(split) < 30:
        raise ValueError("Для обучения нужно не менее 30 пар текстов")

    train, rest = split_holdout(split, ratio=0.4)
    validation, test = split_holdout(rest, ratio=0.5)
    return dataset.name, {"train": train, "validation": validation, "test": test}


def _save_model_record(result, *, dataset: Dataset, kind: str, run: TrainingRun) -> MLModel:
    """Сохранить модель в корень репозитория и зарегистрировать в БД.

    Встроенные наборы пишут канонические model1.pkl / model2.pkl.
    Обучение на загруженном наборе сохраняется отдельно, чтобы не перезаписать
    основную модель слабым демонстрационным набором.
    """
    if dataset.slug:
        root_name = ROOT_MODEL_FILES[kind]
    else:
        root_name = f"model_custom_{run.pk}.pkl"
    root_path = PROJECT_ROOT / root_name
    save_model(result.model, root_path)

    choice = KIND_TO_CHOICE[kind]
    version = str(MLModel.objects.filter(kind=choice).count() + 1)
    name = f"{dataset.slug or 'custom'}-{kind}"

    record = MLModel(
        name=name,
        version=version,
        kind=choice,
        params=result.params,
        metrics=result.metrics,
        threshold=result.threshold,
        trained_at=timezone.now(),
        created_by=run.created_by,
        is_active=not MLModel.objects.filter(is_active=True).exists(),
    )
    record.file.save(root_name, ContentFile(root_path.read_bytes()), save=False)
    record.save()
    return record


def _train_worker(run_id: int) -> None:
    """Тело фонового обучения. Выполняется в отдельном потоке."""
    close_old_connections()
    run = TrainingRun.objects.select_related("dataset").get(pk=run_id)

    try:
        run.status = TrainingRun.Status.RUNNING
        run.save(update_fields=["status"])

        kind = run.params.get("model_kind", "lexical")
        dataset = run.dataset

        title, splits = splits_for_dataset(dataset)
        run.log = f"Набор: {title}\n train={len(splits['train'])}, validation={len(splits['validation'])}, test={len(splits['test'])}\n"

        extra_features = None
        extra_names: tuple[str, ...] = ()
        if kind == "embeddings":
            run.log += "Расчёт эмбеддингов rubert-tiny2...\n"
            extra_features = {
                name: split_cosine(split, cache_key=f"{dataset.slug or dataset.pk}_{name}")
                for name, split in splits.items()
            }
            extra_names = ("embedding_cosine",)

        result = train_baseline(
            splits["train"],
            splits["validation"],
            splits["test"],
            extra_features=extra_features,
            extra_names=extra_names,
        )

        result.metrics.update(
            {
                "dataset": dataset.slug or dataset.name,
                "model_kind": kind,
                "embedding_model": "cointegrated/rubert-tiny2" if kind == "embeddings" else None,
            }
        )

        record = _save_model_record(result, dataset=dataset, kind=kind, run=run)
        save_metrics(result.metrics, PROJECT_ROOT / METRICS_FILES[kind])
        save_json(
            {"features": result.feature_importance, "params": result.params},
            PROJECT_ROOT / FEATURES_FILES[kind],
        )

        run.model = record
        run.metrics = result.metrics
        run.status = TrainingRun.Status.DONE
        run.log += (
            f"Accuracy={result.metrics['accuracy']:.4f}, F1={result.metrics['f1']:.4f}, "
            f"ROC-AUC={result.metrics['roc_auc']:.4f}\nМодель: {ROOT_MODEL_FILES[kind]}"
        )

        # Построчные метрики — для сравнения версий и графиков в админке
        from ml.models import Metric

        Metric.objects.filter(training_run=run).delete()
        Metric.objects.bulk_create(
            [
                Metric(training_run=run, name=name, value=float(value))
                for name, value in result.metrics.items()
                if isinstance(value, (int, float)) and not isinstance(value, bool)
            ]
        )
    except Exception as exc:  # noqa: BLE001 - статус и лог для пользователя
        run.status = TrainingRun.Status.FAILED
        run.log += f"\nОшибка: {exc}\n{traceback.format_exc(limit=3)}"
    finally:
        run.finished_at = timezone.now()
        run.save()
        close_old_connections()


def start_training(run: TrainingRun) -> None:
    """Запустить обучение в фоновом потоке."""
    thread = threading.Thread(
        target=_train_worker, args=(run.pk,), daemon=True, name=f"training-{run.pk}"
    )
    thread.start()


def has_running_training() -> bool:
    """Есть ли незавершённое обучение (в очереди или выполняется)."""
    return TrainingRun.objects.filter(
        status__in=[TrainingRun.Status.PENDING, TrainingRun.Status.RUNNING]
    ).exists()


def get_active_model() -> MLModel | None:
    return MLModel.objects.filter(is_active=True).first()


def predict_pair(left: str, right: str) -> tuple[float | None, MLModel | None]:
    """Вероятность «пересказ» по активной модели. None, если модели нет или она не загрузилась."""
    record = get_active_model()
    if not record or not record.file:
        return None, record

    try:
        model = load_model(Path(record.file.path))
        features = pair_features(left, right)
        if record.kind == MLModel.Kind.DL:
            features.append(float(pair_cosine([left], [right])[0]))
        probability = float(model.predict_proba([features])[0, 1])
        return probability, record
    except Exception:  # noqa: BLE001 - инференс не должен ломать проверку
        return None, record
