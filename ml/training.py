"""Обучение и оценка классификатора схожести пар текстов.

Схема эксперимента:
1. признаки считаются для каждой пары независимо (ml.features);
2. подбирается параметр регуляризации C по валидационной выборке;
3. порог отсечения подбирается максимизацией F1 на валидации;
4. итоговая модель обучается на train + validation и оценивается на test;
5. дополнительно считается кросс-валидация на train для оценки устойчивости.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.dataset import TextPairSplit
from ml.features import FEATURE_NAMES, feature_importance_rows, features_matrix

RANDOM_STATE = 42
DEFAULT_C_GRID = (0.1, 1.0, 10.0)
THRESHOLD_GRID = tuple(round(0.30 + 0.01 * step, 2) for step in range(41))  # 0.30…0.70


@dataclass
class TrainResult:
    """Результат обучения: модель, метрики и данные для графиков."""

    model: Pipeline
    metrics: dict
    params: dict
    threshold: float
    cv_scores: list[float]
    y_true: list[int]
    y_proba: list[float]
    y_pred: list[int]
    feature_importance: list[dict] = field(default_factory=list)


def build_pipeline(*, c_value: float = 1.0) -> Pipeline:
    """Масштабирование признаков + логистическая регрессия."""
    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "classifier",
                LogisticRegression(
                    C=c_value,
                    max_iter=3000,
                    class_weight="balanced",
                    random_state=RANDOM_STATE,
                    solver="liblinear",
                ),
            ),
        ]
    )


def predict_proba(model: Pipeline, matrix: np.ndarray) -> list[float]:
    """Вероятность класса «пересказ»."""
    return [float(value) for value in model.predict_proba(matrix)[:, 1]]


def apply_threshold(probabilities: list[float], threshold: float) -> list[int]:
    return [1 if value >= threshold else 0 for value in probabilities]


def tune_threshold(labels: list[int], probabilities: list[float]) -> float:
    """Подобрать порог, максимизирующий F1 на валидации."""
    best_threshold = 0.5
    best_score = -1.0
    for threshold in THRESHOLD_GRID:
        predictions = apply_threshold(probabilities, threshold)
        score = f1_score(labels, predictions, zero_division=0)
        if score > best_score:
            best_score, best_threshold = score, threshold
    return best_threshold


def evaluate(labels: list[int], probabilities: list[float], threshold: float) -> tuple[dict, list[int]]:
    """Рассчитать метрики качества для выбранного порога."""
    predictions = apply_threshold(probabilities, threshold)
    matrix = confusion_matrix(labels, predictions, labels=[0, 1]).tolist()

    metrics = {
        "accuracy": round(float(accuracy_score(labels, predictions)), 4),
        "precision": round(float(precision_score(labels, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(labels, predictions, zero_division=0)), 4),
        "f1": round(float(f1_score(labels, predictions, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(labels, probabilities)), 4),
        "threshold": threshold,
        "support": len(labels),
        "confusion_matrix": matrix,
    }
    return metrics, predictions


def _stack(
    split: TextPairSplit, extra: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    matrix = features_matrix(split.pairs())
    if extra is not None:
        matrix = np.hstack([matrix, extra.reshape(-1, 1)])
    labels = np.asarray(split.labels, dtype=int)
    return matrix, labels


def train_baseline(
    train: TextPairSplit,
    validation: TextPairSplit,
    test: TextPairSplit,
    *,
    c_grid: tuple[float, ...] = DEFAULT_C_GRID,
    cv_folds: int = 5,
    extra_features: dict[str, np.ndarray] | None = None,
    extra_names: tuple[str, ...] = (),
) -> TrainResult:
    """Обучить модель и вернуть метрики с артефактами для отчёта.

    extra_features позволяет добавить к лексическим признакам внешние колонки,
    например косинус эмбеддингов (ключи: train / validation / test).
    """
    extras = extra_features or {}
    x_train, y_train = _stack(train, extras.get("train"))
    x_validation, y_validation = _stack(validation, extras.get("validation"))
    x_test, y_test = _stack(test, extras.get("test"))

    # 1. Подбор C по валидационной выборке
    search_log: list[dict] = []
    best_c = c_grid[0]
    best_f1 = -1.0
    best_threshold = 0.5

    for c_value in c_grid:
        candidate = build_pipeline(c_value=c_value).fit(x_train, y_train)
        probabilities = predict_proba(candidate, x_validation)
        threshold = tune_threshold(list(y_validation), probabilities)
        val_metrics, _ = evaluate(list(y_validation), probabilities, threshold)
        search_log.append({"C": c_value, "f1": val_metrics["f1"], "accuracy": val_metrics["accuracy"]})
        if val_metrics["f1"] > best_f1:
            best_f1 = val_metrics["f1"]
            best_c = c_value
            best_threshold = threshold

    # 2. Кросс-валидация на обучающей выборке
    folds = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=RANDOM_STATE)
    cv_scores = cross_val_score(
        build_pipeline(c_value=best_c), x_train, y_train, cv=folds, scoring="accuracy"
    )

    # 3. Итоговая модель на train + validation
    x_final = np.vstack([x_train, x_validation])
    y_final = np.concatenate([y_train, y_validation])
    model = build_pipeline(c_value=best_c).fit(x_final, y_final)

    probabilities = predict_proba(model, x_test)
    metrics, predictions = evaluate(list(y_test), probabilities, best_threshold)

    metrics.update(
        {
            "model": "logistic_regression",
            "feature_count": int(x_final.shape[1]),
            "extra_features": list(extra_names),
            "train_size": int(len(y_final)),
            "validation_size": int(len(y_validation)),
            "test_size": int(len(y_test)),
            "cv_mean": round(float(np.mean(cv_scores)), 4),
            "cv_std": round(float(np.std(cv_scores)), 4),
            "cv_folds": cv_folds,
            "c_value": best_c,
            "param_search": search_log,
        }
    )

    coefficients = model.named_steps["classifier"].coef_[0]

    return TrainResult(
        model=model,
        metrics=metrics,
        params={"C": best_c, "threshold": best_threshold, "cv_folds": cv_folds},
        threshold=best_threshold,
        cv_scores=[round(float(score), 4) for score in cv_scores],
        y_true=[int(value) for value in y_test],
        y_proba=[round(float(value), 6) for value in probabilities],
        y_pred=[int(value) for value in predictions],
        feature_importance=feature_importance_rows(
            coefficients, tuple(FEATURE_NAMES) + tuple(extra_names)
        ),
    )


def compare_experiments(results: dict[str, TrainResult]) -> list[dict]:
    """Собрать таблицу сравнения версий модели (для раздела «улучшение модели»)."""
    rows = []
    for version, result in results.items():
        rows.append(
            {
                "version": version,
                "accuracy": result.metrics["accuracy"],
                "precision": result.metrics["precision"],
                "recall": result.metrics["recall"],
                "f1": result.metrics["f1"],
                "roc_auc": result.metrics["roc_auc"],
                "threshold": result.threshold,
                "params": result.params,
            }
        )
    return rows
