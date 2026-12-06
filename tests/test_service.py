"""Тесты сервисного слоя сравнения: вердикты, сохранение, поиск по корпусу."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from accounts.models import User
from documents.models import Document
from documents.services import ingest_document
from similarity.models import Comparison, MatchFragment
from similarity.service import (
    compare_and_save,
    compare_texts,
    judge_verdict,
    judge_verdict_metrics,
    search_corpus,
)

LEFT = (
    "Проверка текстовых документов на заимствования включает сравнение пар текстов. "
    "Система рассчитывает метрики схожести и находит совпадающие фрагменты. "
    "Результаты сохраняются в истории проверок и выгружаются в отчёт. "
) * 3

RIGHT = (
    "Бухгалтерский учёт операций включает проводки по счетам и расчёт баланса. "
    "Финансовая отчётность формируется по итогам квартала. "
) * 3


@pytest.fixture
def user(db):
    return User.objects.create_user(username="student", password="strong-password-123")


def test_judge_verdict_thresholds():
    assert judge_verdict_metrics({"cosine": 0.97}) == Comparison.Verdict.DUPLICATE
    assert judge_verdict_metrics({"cosine": 0.75}) == Comparison.Verdict.PARAPHRASE
    assert judge_verdict_metrics({"cosine": 0.45}) == Comparison.Verdict.RELATED
    assert judge_verdict_metrics({"cosine": 0.05}) == Comparison.Verdict.DIFFERENT


def test_no_model_means_metrics_decide():
    verdict, metrics_verdict, model_verdict, source = judge_verdict({"cosine": 0.45})

    assert verdict == Comparison.Verdict.RELATED
    assert metrics_verdict == Comparison.Verdict.RELATED
    assert model_verdict == Comparison.Verdict.UNKNOWN
    assert source == Comparison.VerdictSource.METRICS


def test_confident_model_overrides_metrics_to_paraphrase():
    scores = {"cosine": 0.10, "dice": 0.0, "containment": 0.0, "token_overlap": 0.05}
    verdict, metrics_verdict, model_verdict, source = judge_verdict(scores, probability=0.9)

    assert metrics_verdict == Comparison.Verdict.DIFFERENT
    assert model_verdict == Comparison.Verdict.PARAPHRASE
    assert verdict == Comparison.Verdict.PARAPHRASE
    assert source == Comparison.VerdictSource.MODEL


def test_confident_model_overrides_metrics_to_different():
    scores = {"cosine": 0.80, "dice": 0.7, "containment": 0.7, "token_overlap": 0.8}
    verdict, metrics_verdict, model_verdict, source = judge_verdict(scores, probability=0.1)

    assert metrics_verdict == Comparison.Verdict.PARAPHRASE
    assert model_verdict == Comparison.Verdict.DIFFERENT
    assert verdict == Comparison.Verdict.DIFFERENT
    assert source == Comparison.VerdictSource.MODEL


def test_uncertain_model_falls_back_to_metrics():
    scores = {"cosine": 0.75, "dice": 0.0, "containment": 0.0, "token_overlap": 0.1}
    verdict, metrics_verdict, model_verdict, source = judge_verdict(scores, probability=0.5)

    assert model_verdict == Comparison.Verdict.UNKNOWN
    assert verdict == Comparison.Verdict.PARAPHRASE
    assert verdict == metrics_verdict
    assert source == Comparison.VerdictSource.HYBRID


def test_hard_duplicate_wins_over_uncertain_model():
    scores = {"cosine": 0.99, "dice": 0.9, "containment": 0.99, "token_overlap": 0.9}
    verdict, _, _, source = judge_verdict(scores, probability=0.05)

    assert verdict == Comparison.Verdict.DUPLICATE
    assert source == Comparison.VerdictSource.METRICS


def test_verdict_refinement_and_conflict_flags():
    """Уточнение и конфликт — разные ситуации, их нельзя смешивать."""
    refinement = Comparison(
        verdict_metrics=Comparison.Verdict.RELATED,
        verdict_model=Comparison.Verdict.PARAPHRASE,
        probability=0.9,
    )
    assert refinement.verdict_refinement is True
    assert refinement.verdict_conflict is False
    assert refinement.verdict_model_label == "Пересказ"

    conflict = Comparison(
        verdict_metrics=Comparison.Verdict.PARAPHRASE,
        verdict_model=Comparison.Verdict.DIFFERENT,
        probability=0.05,
    )
    assert conflict.verdict_conflict is True
    assert conflict.verdict_refinement is False
    assert conflict.verdict_model_label == "Не пересказ"

    uncertain = Comparison(
        verdict_metrics=Comparison.Verdict.RELATED,
        verdict_model=Comparison.Verdict.UNKNOWN,
        probability=0.5,
    )
    assert uncertain.verdict_model_label == "Не уверена"
    assert uncertain.verdict_conflict is False
    assert uncertain.verdict_refinement is False


def test_compare_identical_texts_returns_duplicate():
    result = compare_texts(LEFT, LEFT)
    assert result.verdict == Comparison.Verdict.DUPLICATE
    assert result.scores["cosine"] == pytest.approx(1.0, abs=1e-6)
    assert result.fragments
    assert result.duration_ms >= 0


def test_compare_unrelated_texts_returns_different():
    result = compare_texts(LEFT, RIGHT)
    assert result.verdict == Comparison.Verdict.DIFFERENT
    assert result.scores["cosine"] < 0.2


@pytest.mark.django_db
def test_compare_and_save_creates_comparison_and_fragments(user):
    comparison = compare_and_save(
        owner=user,
        left_text=LEFT,
        right_text=LEFT,
        left_title="Работа 1",
        right_title="Работа 2",
    )

    assert comparison.pk is not None
    assert comparison.verdict == Comparison.Verdict.DUPLICATE
    assert comparison.verdict_metrics == Comparison.Verdict.DUPLICATE
    assert comparison.verdict_model == Comparison.Verdict.UNKNOWN
    assert comparison.verdict_source == Comparison.VerdictSource.METRICS
    assert comparison.scores["cosine"] == pytest.approx(1.0, abs=1e-6)
    assert MatchFragment.objects.filter(comparison=comparison).count() >= 1
    assert comparison.left_title == "Работа 1"


@pytest.mark.django_db
def test_compare_and_save_stores_model_verdict(user):
    comparison = compare_and_save(
        owner=user,
        left_text=LEFT,
        right_text=RIGHT,
        probability=0.92,
    )

    assert comparison.verdict == Comparison.Verdict.PARAPHRASE
    assert comparison.verdict_model == Comparison.Verdict.PARAPHRASE
    assert comparison.verdict_metrics == Comparison.Verdict.DIFFERENT
    assert comparison.verdict_source == Comparison.VerdictSource.MODEL
    assert comparison.probability == 0.92


@pytest.mark.django_db
def test_search_corpus_ranks_matching_document_first(user):
    relevant = ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("relevant.txt", LEFT.encode("utf-8")),
        title="Релевантный документ",
        is_corpus=True,
    )
    noise = ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("noise.txt", RIGHT.encode("utf-8")),
        title="Посторонний документ",
        is_corpus=True,
    )

    results = search_corpus(
        query="сравнение текстов и метрики схожести документов",
        queryset=Document.objects.filter(is_corpus=True),
        limit=5,
    )

    assert results
    assert results[0]["document"] == relevant
    assert all(item["document"] != noise or item["rank"] < 1 for item in results)


@pytest.mark.django_db
def test_search_corpus_returns_empty_for_empty_corpus():
    assert search_corpus(query="любой текст", queryset=Document.objects.none()) == []
