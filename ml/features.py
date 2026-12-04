"""Признаки пары текстов для классификатора.

Признаки считаются независимо для каждой пары (не требуют обучения словаря),
поэтому одинаково работают и при обучении, и при инференсе.
"""
from __future__ import annotations

from typing import Iterable, Sequence

import numpy as np

from similarity.metrics import (
    containment_max,
    cosine_combined,
    dice,
    jaccard,
    levenshtein_ratio,
    sequence_ratio,
    token_overlap,
)
from similarity.textproc import normalize_text, tokenize

FEATURE_NAMES: tuple[str, ...] = (
    "cosine_word",
    "cosine_char",
    "cosine_combined",
    "jaccard_3",
    "dice_3",
    "containment",
    "token_overlap",
    "levenshtein",
    "sequence",
    "length_ratio",
    "length_diff_rel",
    "shared_tokens_ratio",
)


def _token_stats(left: str, right: str) -> tuple[float, float, float]:
    """Отношение длин, относительная разница длин и доля общих токенов."""
    first = normalize_text(left)
    second = normalize_text(right)
    longest = max(len(first), len(second)) or 1

    length_ratio = min(len(first), len(second)) / longest
    length_diff = abs(len(first) - len(second)) / longest

    first_tokens = set(tokenize(first))
    second_tokens = set(tokenize(second))
    union = first_tokens | second_tokens
    shared_ratio = len(first_tokens & second_tokens) / len(union) if union else 0.0

    return round(length_ratio, 4), round(length_diff, 4), round(shared_ratio, 4)


def pair_features(left: str, right: str) -> list[float]:
    """Вектор признаков для одной пары текстов."""
    cosine = cosine_combined(left, right)
    length_ratio, length_diff, shared_ratio = _token_stats(left, right)

    return [
        cosine["cosine_word"],
        cosine["cosine_char"],
        cosine["cosine"],
        jaccard(left, right),
        dice(left, right),
        containment_max(left, right),
        token_overlap(left, right),
        levenshtein_ratio(left, right),
        sequence_ratio(left, right),
        length_ratio,
        length_diff,
        shared_ratio,
    ]


def features_matrix(pairs: Iterable[tuple[str, str]]) -> np.ndarray:
    """Матрица признаков для набора пар."""
    rows = [pair_features(left, right) for left, right in pairs]
    if not rows:
        return np.empty((0, len(FEATURE_NAMES)), dtype=float)
    return np.asarray(rows, dtype=float)


def feature_importance_rows(
    coefficients: Sequence[float], names: Sequence[str] = FEATURE_NAMES
) -> list[dict]:
    """Сопоставить коэффициенты модели с названиями признаков."""
    rows = [
        {"feature": name, "coefficient": round(float(value), 4)}
        for name, value in zip(names, coefficients)
    ]
    rows.sort(key=lambda item: abs(item["coefficient"]), reverse=True)
    return rows
