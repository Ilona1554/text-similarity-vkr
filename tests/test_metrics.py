"""Тесты метрик схожести."""
from __future__ import annotations

import pytest

from similarity.metrics import (
    bm25_scores,
    containment,
    containment_max,
    cosine_combined,
    cosine_tfidf,
    dice,
    jaccard,
    levenshtein_ratio,
    normalized_scores,
    sequence_ratio,
    token_overlap,
)

TEXT = (
    "Проверка текстовых документов на заимствования включает сравнение пар текстов, "
    "поиск совпадающих фрагментов и формирование отчёта с результатами."
)
OTHER = (
    "Бухгалтерский учёт операций включает проводки по счетам, расчёт баланса "
    "и подготовку финансовой отчётности предприятия."
)


def test_identical_texts_have_maximum_scores():
    assert cosine_tfidf(TEXT, TEXT) == pytest.approx(1.0, abs=1e-6)
    assert jaccard(TEXT, TEXT) == 1.0
    assert dice(TEXT, TEXT) == 1.0
    assert containment(TEXT, TEXT) == 1.0
    assert levenshtein_ratio(TEXT, TEXT) == 1.0
    assert sequence_ratio(TEXT, TEXT) == 1.0


def test_unrelated_texts_have_low_scores():
    assert cosine_tfidf(TEXT, OTHER) < 0.2
    assert jaccard(TEXT, OTHER) < 0.05
    assert token_overlap(TEXT, OTHER) < 0.3


def test_cosine_combined_returns_three_components():
    scores = cosine_combined(TEXT, OTHER)
    assert set(scores) == {"cosine_word", "cosine_char", "cosine"}
    assert 0.0 <= scores["cosine"] <= 1.0


def test_containment_is_directional():
    short = "поиск совпадающих фрагментов в текстах"
    long = short + " " + "Дополнительный текст про отчёты и метрики качества проверки."

    assert containment(short, long) == 1.0
    assert containment(long, short) < 1.0
    assert containment_max(short, long) == 1.0


def test_empty_texts_return_zero():
    assert cosine_tfidf("", "") == 0.0
    assert jaccard("", "") == 0.0
    assert dice("", "") == 0.0
    assert levenshtein_ratio("", "") == 0.0
    assert sequence_ratio("", "") == 0.0


def test_bm25_ranks_relevant_document_first():
    documents = [OTHER, TEXT, "Погода в Москве сегодня солнечная и тёплая."]
    scores = bm25_scores("сравнение текстов на заимствования", documents)

    assert len(scores) == 3
    assert scores[1] > scores[0]
    assert scores[1] > scores[2]


def test_normalized_scores_scale_to_unit_range():
    assert normalized_scores([0, 5, 10]) == [0.0, 0.5, 1.0]
    assert normalized_scores([0, 0]) == [0.0, 0.0]
    assert normalized_scores([]) == []


def test_sequence_ratio_uses_prefix_for_long_texts():
    """Регрессия B-02: на длинных текстах сравнивается префикс, а не весь текст."""
    base = "слово " * 1500  # ~9000 символов
    left = base + "совершенно другой конец"
    right = base + "иное завершение"

    assert sequence_ratio(left, right) == 1.0


def test_levenshtein_ratio_uses_prefix_for_long_texts():
    base = "символ " * 4000  # ~28000 символов
    left = base + "конец один"
    right = base + "конец два"

    assert levenshtein_ratio(left, right) == 1.0
