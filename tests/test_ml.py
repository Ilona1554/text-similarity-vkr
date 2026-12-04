"""Тесты ML-части: признаки, датасет, обучение и реестр моделей."""
from __future__ import annotations

import numpy as np
import pytest

from ml.dataset import TextPairSplit, map_paraphraser_label, read_csv, split_holdout, write_csv
from ml.embeddings import cosine_rows
from ml.features import FEATURE_NAMES, feature_importance_rows, features_matrix, pair_features
from ml.registry import load_metrics, load_model, save_metrics, save_model
from ml.training import (
    apply_threshold,
    build_pipeline,
    compare_experiments,
    evaluate,
    train_baseline,
    tune_threshold,
)

SAME_A = "Система сравнивает тексты и находит совпадающие фрагменты документа."
SAME_B = "Система сравнивает тексты и находит совпадающие фрагменты документа."
OTHER = "Погода на море солнечная, туристы отдыхают на пляже и купаются."


def make_split(positive: int, negative: int, offset: int = 0) -> TextPairSplit:
    """Синтетический, но разделимый набор: похожие пары против несвязанных."""
    left: list[str] = []
    right: list[str] = []
    labels: list[int] = []

    for index in range(positive):
        base = f"проверка текстовых документов на заимствования сравнение пар текстов {offset + index}"
        left.append(base)
        right.append(base + " совпадающий фрагмент")
        labels.append(1)

    for index in range(negative):
        left.append(f"погода море пляж отпуск солнце туристы {offset + index}")
        right.append(f"бухгалтерский учет проводки счета баланс отчетность {offset + index}")
        labels.append(0)

    return TextPairSplit(left=left, right=right, labels=labels)


# --- признаки ---

def test_feature_vector_has_expected_length():
    assert len(pair_features(SAME_A, SAME_B)) == len(FEATURE_NAMES)


def test_identical_pair_has_maximum_similarity_features():
    values = dict(zip(FEATURE_NAMES, pair_features(SAME_A, SAME_B)))

    assert values["cosine_combined"] == pytest.approx(1.0, abs=1e-6)
    assert values["jaccard_3"] == 1.0
    assert values["dice_3"] == 1.0
    assert values["length_ratio"] == 1.0
    assert values["length_diff_rel"] == 0.0
    assert values["levenshtein"] == 1.0


def test_unrelated_pair_has_low_similarity_features():
    values = dict(zip(FEATURE_NAMES, pair_features(SAME_A, OTHER)))

    assert values["cosine_combined"] < 0.2
    assert values["jaccard_3"] < 0.1
    assert values["length_ratio"] < 1.0


def test_features_matrix_shape_and_empty_case():
    matrix = features_matrix([(SAME_A, SAME_B), (SAME_A, OTHER)])
    assert matrix.shape == (2, len(FEATURE_NAMES))
    assert features_matrix([]).shape == (0, len(FEATURE_NAMES))


def test_feature_importance_sorted_by_absolute_value():
    coefficients = [0.1, -2.0, 0.5] + [0.0] * (len(FEATURE_NAMES) - 3)
    rows = feature_importance_rows(coefficients)

    assert rows[0]["feature"] == FEATURE_NAMES[1]
    assert pytest.approx(rows[0]["coefficient"]) == -2.0
    assert len(rows) == len(FEATURE_NAMES)


# --- датасет ---

def test_csv_roundtrip(tmp_path):
    split = make_split(positive=3, negative=2)
    path = write_csv(tmp_path / "sample.csv", split)
    loaded = read_csv(path)

    assert len(loaded) == 5
    assert loaded.labels == split.labels
    assert loaded.left == split.left
    assert loaded.positive_ratio == 0.6


def test_map_paraphraser_label_binary():
    assert map_paraphraser_label(1) == 1
    assert map_paraphraser_label(0) == 1
    assert map_paraphraser_label(-1) == 0
    assert map_paraphraser_label("0") == 1

    with pytest.raises(ValueError):
        map_paraphraser_label(7)


def test_split_holdout_is_deterministic_and_stratified():
    split = TextPairSplit(
        left=[f"левое {index}" for index in range(100)],
        right=[f"правое {index}" for index in range(100)],
        labels=[index % 2 for index in range(100)],
    )

    train_a, validation_a = split_holdout(split, ratio=0.2, seed=42)
    train_b, validation_b = split_holdout(split, ratio=0.2, seed=42)

    assert len(validation_a) == 20
    assert len(train_a) == 80
    assert validation_a.left == validation_b.left
    assert train_a.labels == train_b.labels
    assert sum(validation_a.labels) == 10


def test_cosine_rows_computes_dot_product():
    left = np.array([[1.0, 0.0], [0.0, 1.0]])
    right = np.array([[1.0, 0.0], [1.0, 0.0]])

    assert np.allclose(cosine_rows(left, right), [1.0, 0.0])

    with pytest.raises(ValueError):
        cosine_rows(np.zeros((2, 2)), np.zeros((3, 2)))


# --- обучение ---

def test_train_baseline_reaches_high_accuracy_on_separable_data():
    result = train_baseline(
        make_split(20, 20),
        make_split(6, 6, offset=100),
        make_split(6, 6, offset=200),
        c_grid=(1.0,),
        cv_folds=3,
    )

    assert result.metrics["accuracy"] >= 0.9
    assert result.metrics["f1"] >= 0.9
    assert result.metrics["roc_auc"] >= 0.9
    assert 0.3 <= result.threshold <= 0.7
    assert len(result.cv_scores) == 3
    assert result.metrics["feature_count"] == len(FEATURE_NAMES)
    assert len(result.y_proba) == 12


def test_threshold_tuning_returns_grid_value():
    labels = [0, 0, 1, 1]
    probabilities = [0.1, 0.2, 0.8, 0.9]
    threshold = tune_threshold(labels, probabilities)

    assert 0.3 <= threshold <= 0.7
    assert apply_threshold(probabilities, threshold) == labels


def test_evaluate_returns_confusion_matrix():
    metrics, predictions = evaluate([0, 1, 1, 0], [0.1, 0.9, 0.6, 0.4], 0.5)

    assert metrics["accuracy"] == 1.0
    assert metrics["confusion_matrix"] == [[2, 0], [0, 2]]
    assert predictions == [0, 1, 1, 0]


def test_compare_experiments_builds_rows():
    result = train_baseline(
        make_split(10, 10), make_split(4, 4, 50), make_split(4, 4, 90), c_grid=(1.0,), cv_folds=2
    )
    rows = compare_experiments({"v1": result})

    assert rows[0]["version"] == "v1"
    assert rows[0]["accuracy"] == result.metrics["accuracy"]


def test_train_accepts_extra_feature_column():
    train = make_split(10, 10)
    validation = make_split(4, 4, 50)
    test = make_split(4, 4, 90)

    extra = {
        name: np.full(len(split), 0.5, dtype=float)
        for name, split in (("train", train), ("validation", validation), ("test", test))
    }

    result = train_baseline(
        train,
        validation,
        test,
        c_grid=(1.0,),
        cv_folds=2,
        extra_features=extra,
        extra_names=("embedding_cosine",),
    )

    assert result.metrics["feature_count"] == len(FEATURE_NAMES) + 1
    assert result.metrics["extra_features"] == ["embedding_cosine"]
    assert any(row["feature"] == "embedding_cosine" for row in result.feature_importance)


# --- реестр моделей ---

def test_save_and_load_model_roundtrip(tmp_path):
    matrix = np.array([[0.0, 0.0], [1.0, 1.0], [0.1, 0.2], [1.1, 0.9]])
    labels = np.array([0, 1, 0, 1])
    model = build_pipeline().fit(matrix, labels)

    path = save_model(model, tmp_path / "model.pkl")
    loaded = load_model(path)

    assert list(loaded.predict([[0.0, 0.0]])) == [0]
    assert list(loaded.predict([[1.0, 1.0]])) == [1]


def test_load_model_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_model(tmp_path / "absent.pkl")


def test_metrics_roundtrip(tmp_path):
    path = save_metrics({"accuracy": 0.7571, "f1": 0.8278}, tmp_path / "metrics.json")
    assert load_metrics(path)["accuracy"] == 0.7571
    assert load_metrics(tmp_path / "absent.json") == {}
