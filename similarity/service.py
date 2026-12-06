"""Сервисный слой сравнения текстов: метрики, вердикт, сохранение результата."""
from __future__ import annotations

import time
from dataclasses import dataclass

from django.db import transaction

from documents.models import Document
from similarity.matching import find_matching_fragments
from similarity.metrics import (
    bm25_scores,
    containment_max,
    cosine_combined,
    dice,
    jaccard,
    levenshtein_ratio,
    normalized_scores,
    sequence_ratio,
    token_overlap,
)
from similarity.models import Comparison, MatchFragment

# Пороги подобраны по результатам экспериментов (раздел 2.7 отчёта).
DUPLICATE_THRESHOLD = 0.95
PARAPHRASE_THRESHOLD = 0.72
RELATED_THRESHOLD = 0.40
DIFFERENT_THRESHOLD = 0.15

# Границы уверенности ML-модели для итогового вердикта.
# Ниже LOW — уверенно «не пересказ», выше HIGH — уверенно «пересказ»,
# между ними модель не уверена и решение принимают лексические метрики.
MODEL_LOW_THRESHOLD = 0.35
MODEL_HIGH_THRESHOLD = 0.65


@dataclass(frozen=True)
class ComparisonResult:
    """Результат сравнения без привязки к БД."""

    scores: dict[str, float]
    verdict: str
    fragments: list[dict]
    duration_ms: int

    @property
    def cosine(self) -> float:
        return self.scores.get("cosine", 0.0)


def compute_scores(left: str, right: str) -> dict[str, float]:
    """Рассчитать все метрики схожести пары текстов."""
    scores: dict[str, float] = {}
    scores.update(cosine_combined(left, right))
    scores["jaccard"] = jaccard(left, right)
    scores["dice"] = dice(left, right)
    scores["containment"] = containment_max(left, right)
    scores["levenshtein"] = levenshtein_ratio(left, right)
    scores["sequence"] = sequence_ratio(left, right)
    scores["token_overlap"] = token_overlap(left, right)
    return scores


def judge_verdict_metrics(scores: dict[str, float]) -> str:
    """Вердикт только по лексическим метрикам."""
    cosine = scores.get("cosine", 0.0)
    containment = scores.get("containment", 0.0)
    dice_score = scores.get("dice", 0.0)
    overlap = scores.get("token_overlap", 0.0)

    if cosine >= DUPLICATE_THRESHOLD or containment >= DUPLICATE_THRESHOLD:
        return Comparison.Verdict.DUPLICATE
    if cosine >= PARAPHRASE_THRESHOLD or dice_score >= 0.65 or containment >= 0.80:
        return Comparison.Verdict.PARAPHRASE
    if cosine >= RELATED_THRESHOLD or overlap >= 0.50:
        return Comparison.Verdict.RELATED
    if max(cosine, dice_score, overlap) < DIFFERENT_THRESHOLD:
        return Comparison.Verdict.DIFFERENT
    return Comparison.Verdict.RELATED


def judge_verdict(
    scores: dict[str, float], *, probability: float | None = None
) -> tuple[str, str, str, str]:
    """Итоговый вердикт, вердикт по метрикам, вердикт по модели и источник решения.

    Схема:
    1. Явное копирование (косинус или вложенность ≥ 0.95) — «полное совпадение»
       независимо от модели.
    2. Модель уверена (p ≥ 0.65 или p ≤ 0.35) — решает модель.
    3. Модель не уверена (0.35…0.65) или отсутствует — решают метрики.
    """
    metrics_verdict = judge_verdict_metrics(scores)

    model_verdict = Comparison.Verdict.UNKNOWN
    if probability is not None:
        if probability >= MODEL_HIGH_THRESHOLD:
            model_verdict = Comparison.Verdict.PARAPHRASE
        elif probability <= MODEL_LOW_THRESHOLD:
            model_verdict = Comparison.Verdict.DIFFERENT

    cosine = scores.get("cosine", 0.0)
    containment = scores.get("containment", 0.0)
    if cosine >= DUPLICATE_THRESHOLD or containment >= DUPLICATE_THRESHOLD:
        return (
            Comparison.Verdict.DUPLICATE,
            metrics_verdict,
            model_verdict,
            Comparison.VerdictSource.METRICS,
        )

    if probability is None:
        return (
            metrics_verdict,
            metrics_verdict,
            model_verdict,
            Comparison.VerdictSource.METRICS,
        )

    if model_verdict != Comparison.Verdict.UNKNOWN:
        return (
            model_verdict,
            metrics_verdict,
            model_verdict,
            Comparison.VerdictSource.MODEL,
        )

    return (
        metrics_verdict,
        metrics_verdict,
        model_verdict,
        Comparison.VerdictSource.HYBRID,
    )


def compare_texts(left: str, right: str, *, with_fragments: bool = True) -> ComparisonResult:
    """Полное сравнение двух текстов: метрики, вердикт, совпавшие фрагменты."""
    started = time.perf_counter()
    scores = compute_scores(left, right)
    verdict = judge_verdict_metrics(scores)
    fragments = find_matching_fragments(left, right) if with_fragments else []
    duration_ms = int((time.perf_counter() - started) * 1000)
    return ComparisonResult(scores=scores, verdict=verdict, fragments=fragments, duration_ms=duration_ms)


@transaction.atomic
def compare_and_save(
    *,
    owner,
    left_text: str,
    right_text: str,
    left_title: str = "",
    right_title: str = "",
    left_document: Document | None = None,
    right_document: Document | None = None,
    mode: str = Comparison.Mode.PAIR,
    probability: float | None = None,
    model_used=None,
) -> Comparison:
    """Сравнить тексты и сохранить результат вместе с найденными фрагментами."""
    result = compare_texts(left_text, right_text)
    verdict, verdict_metrics, verdict_model, verdict_source = judge_verdict(
        result.scores, probability=probability
    )

    comparison = Comparison.objects.create(
        owner=owner,
        mode=mode,
        left_document=left_document,
        right_document=right_document,
        left_title=left_title or (left_document.title if left_document else "Текст 1"),
        right_title=right_title or (right_document.title if right_document else "Текст 2"),
        left_text=left_text,
        right_text=right_text,
        scores=result.scores,
        verdict=verdict,
        verdict_metrics=verdict_metrics,
        verdict_model=verdict_model,
        verdict_source=verdict_source,
        probability=probability,
        model_used=model_used,
        duration_ms=result.duration_ms,
    )

    MatchFragment.objects.bulk_create(
        [
            MatchFragment(
                comparison=comparison,
                left_start=fragment["left_start"],
                left_end=fragment["left_end"],
                right_start=fragment["right_start"],
                right_end=fragment["right_end"],
                similarity=fragment["similarity"],
                text=fragment["text"],
                matched_text=fragment["matched_text"],
            )
            for fragment in result.fragments
        ]
    )
    return comparison


def search_corpus(*, query: str, queryset, limit: int = 10) -> list[dict]:
    """Ранжировать документы корпуса по BM25 относительно запроса."""
    documents = [document for document in queryset if document.content]
    if not documents:
        return []

    raw_scores = bm25_scores(query, [document.content for document in documents])
    ranks = normalized_scores(raw_scores)

    results = [
        {"document": document, "score": score, "rank": rank}
        for document, score, rank in zip(documents, raw_scores, ranks)
        if score > 0
    ]
    results.sort(key=lambda item: item["score"], reverse=True)
    return results[:limit]
