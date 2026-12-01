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
    assert judge_verdict({"cosine": 0.97}) == Comparison.Verdict.DUPLICATE
    assert judge_verdict({"cosine": 0.75}) == Comparison.Verdict.PARAPHRASE
    assert judge_verdict({"cosine": 0.45}) == Comparison.Verdict.RELATED
    assert judge_verdict({"cosine": 0.05}) == Comparison.Verdict.DIFFERENT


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
    assert comparison.scores["cosine"] == pytest.approx(1.0, abs=1e-6)
    assert MatchFragment.objects.filter(comparison=comparison).count() >= 1
    assert comparison.left_title == "Работа 1"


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
