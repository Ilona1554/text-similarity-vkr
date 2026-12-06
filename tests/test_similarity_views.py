"""Тесты страниц сравнения текстов."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from accounts.models import User
from documents.services import ingest_document
from similarity.models import Comparison
from similarity.service import compare_and_save

LEFT = (
    "Проверка текстовых документов на заимствования включает сравнение пар текстов. "
    "Система рассчитывает метрики схожести и находит совпадающие фрагменты."
) * 2

RIGHT = (
    "Бухгалтерский учёт операций включает проводки по счетам и расчёт баланса. "
    "Финансовая отчётность формируется по итогам квартала."
) * 2


@pytest.fixture
def user(db):
    return User.objects.create_user(username="student", password="strong-password-123")


@pytest.fixture
def other_user(db):
    return User.objects.create_user(username="stranger", password="strong-password-123")


@pytest.mark.django_db
def test_compare_requires_login(client):
    response = client.get(reverse("similarity:compare"))
    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


@pytest.mark.django_db
def test_compare_page_opens(client, user):
    client.force_login(user)
    response = client.get(reverse("similarity:compare"))
    assert response.status_code == 200
    assert "Проверка пары текстов" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_compare_post_creates_comparison_and_redirects(client, user):
    client.force_login(user)
    response = client.post(
        reverse("similarity:compare"),
        {"left_text": LEFT, "right_text": LEFT},
    )

    comparison = Comparison.objects.get(owner=user)
    assert response.status_code == 302
    assert response.url == reverse("similarity:result", args=[comparison.pk])
    assert comparison.verdict == Comparison.Verdict.DUPLICATE


@pytest.mark.django_db
def test_pasted_texts_get_readable_titles(client, user):
    client.force_login(user)
    client.post(
        reverse("similarity:compare"),
        {"left_text": LEFT, "right_text": RIGHT},
    )

    comparison = Comparison.objects.get(owner=user)
    assert comparison.left_title.startswith("Проверка текстовых документов")
    assert comparison.right_title.startswith("Бухгалтерский учёт")
    assert comparison.left_title != comparison.right_title


@pytest.mark.django_db
def test_compare_uses_selected_documents(client, user):
    client.force_login(user)
    first = ingest_document(
        user=user, uploaded_file=SimpleUploadedFile("a.txt", LEFT.encode("utf-8")), title="A"
    )
    second = ingest_document(
        user=user, uploaded_file=SimpleUploadedFile("b.txt", RIGHT.encode("utf-8")), title="B"
    )

    response = client.post(
        reverse("similarity:compare"),
        {"left_document": first.pk, "right_document": second.pk, "left_text": "", "right_text": ""},
    )

    assert response.status_code == 302
    comparison = Comparison.objects.latest("created_at")
    assert comparison.left_title == "A"
    assert comparison.right_title == "B"


@pytest.mark.django_db
def test_compare_rejects_short_texts(client, user):
    client.force_login(user)
    response = client.post(
        reverse("similarity:compare"),
        {"left_text": "короткий текст", "right_text": "ещё текст"},
    )
    assert response.status_code == 200
    assert Comparison.objects.count() == 0


@pytest.mark.django_db
def test_compare_accepts_uploaded_file(client, user, media_root):
    client.force_login(user)
    response = client.post(
        reverse("similarity:compare"),
        {
            "left_file": SimpleUploadedFile("работа.txt", LEFT.encode("utf-8")),
            "right_text": RIGHT,
        },
    )

    comparison = Comparison.objects.latest("created_at")
    assert response.status_code == 302
    assert comparison.left_title == "работа"
    assert comparison.left_document is None
    assert comparison.left_text.startswith("Проверка текстовых документов")


@pytest.mark.django_db
def test_compare_file_has_priority_over_text(client, user, media_root):
    client.force_login(user)
    client.post(
        reverse("similarity:compare"),
        {
            "left_file": SimpleUploadedFile("файл.txt", LEFT.encode("utf-8")),
            "left_text": RIGHT,
            "right_text": RIGHT,
        },
    )

    comparison = Comparison.objects.latest("created_at")
    assert comparison.left_text.startswith("Проверка текстовых документов")


@pytest.mark.django_db
def test_compare_rejects_invalid_uploaded_file(client, user, media_root):
    client.force_login(user)
    response = client.post(
        reverse("similarity:compare"),
        {
            "left_file": SimpleUploadedFile("virus.exe", b"MZ"),
            "right_text": RIGHT,
        },
    )

    assert response.status_code == 200
    assert Comparison.objects.count() == 0
    assert "Неподдерживаемый формат" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_result_page_shows_metrics_and_highlight(client, user):
    comparison = compare_and_save(owner=user, left_text=LEFT, right_text=LEFT)
    client.force_login(user)

    response = client.get(reverse("similarity:result", args=[comparison.pk]))
    content = response.content.decode("utf-8")

    assert response.status_code == 200
    assert "Косинус TF-IDF" in content
    assert "<mark>" in content


@pytest.mark.django_db
def test_result_of_other_user_is_hidden(client, user, other_user):
    comparison = compare_and_save(owner=other_user, left_text=LEFT, right_text=LEFT)
    client.force_login(user)

    response = client.get(reverse("similarity:result", args=[comparison.pk]))
    assert response.status_code == 404


@pytest.mark.django_db
def test_history_lists_comparisons(client, user):
    compare_and_save(owner=user, left_text=LEFT, right_text=LEFT)
    client.force_login(user)

    response = client.get(reverse("similarity:history"))
    assert response.status_code == 200
    assert "История проверок" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_search_finds_corpus_document(client, user):
    ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("corpus.txt", LEFT.encode("utf-8")),
        title="Документ корпуса",
        is_corpus=True,
    )
    client.force_login(user)

    response = client.post(
        reverse("similarity:search"),
        {"query": "сравнение текстов и метрики схожести", "limit": "10"},
    )
    assert response.status_code == 200
    assert "Документ корпуса" in response.content.decode("utf-8")
