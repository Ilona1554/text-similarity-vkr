"""Позитивное тестирование: только корректные данные (TC-P)."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from documents.models import Document
from documents.services import ingest_document
from reports.models import GeneratedReport
from similarity.models import Comparison
from tests.factories import TEXT_OTHER, TEXT_SIMILAR, build_docx, build_pdf


@pytest.mark.django_db
def test_tc_p_01_upload_txt(client, user):
    """TC-P-01: загрузка корректного TXT извлекает текст и создаёт фрагменты."""
    client.force_login(user)
    payload = {
        "title": "TXT документ",
        "file": SimpleUploadedFile("doc.txt", TEXT_SIMILAR.encode("utf-8")),
    }
    response = client.post(reverse("documents:upload"), payload)

    document = Document.objects.get(title="TXT документ")
    assert response.status_code == 302
    assert document.word_count > 0
    assert document.chunks.count() > 0


@pytest.mark.django_db
def test_tc_p_02_upload_docx(client, user):
    """TC-P-02: загрузка DOCX извлекает абзацы и таблицы."""
    client.force_login(user)
    payload = {"file": SimpleUploadedFile("doc.docx", build_docx())}
    client.post(reverse("documents:upload"), payload)

    document = Document.objects.latest("created_at")
    assert "Первый абзац" in document.content
    assert "Ячейка таблицы" in document.content


@pytest.mark.django_db
def test_tc_p_03_upload_pdf_with_text(client, user):
    """TC-P-03: загрузка PDF с текстовым слоем извлекает текст."""
    client.force_login(user)
    payload = {"file": SimpleUploadedFile("doc.pdf", build_pdf("Paraphrase detection"))}
    client.post(reverse("documents:upload"), payload)

    document = Document.objects.latest("created_at")
    assert "Paraphrase detection" in document.content


@pytest.mark.django_db
def test_tc_p_04_compare_pair_of_documents(client, user):
    """TC-P-04: сравнение двух документов формирует вердикт и метрики."""
    first = ingest_document(
        user=user, uploaded_file=SimpleUploadedFile("a.txt", TEXT_SIMILAR.encode("utf-8")), title="A"
    )
    second = ingest_document(
        user=user, uploaded_file=SimpleUploadedFile("b.txt", TEXT_SIMILAR.encode("utf-8")), title="B"
    )
    client.force_login(user)

    response = client.post(
        reverse("similarity:compare"),
        {"left_document": first.pk, "right_document": second.pk},
        follow=True,
    )

    comparison = Comparison.objects.latest("created_at")
    assert response.status_code == 200
    assert comparison.verdict == Comparison.Verdict.DUPLICATE
    assert comparison.scores["cosine"] == pytest.approx(1.0, abs=1e-6)


@pytest.mark.django_db
def test_tc_p_05_corpus_search(client, user):
    """TC-P-05: поиск по корпусу возвращает релевантный документ."""
    ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("corpus.txt", TEXT_SIMILAR.encode("utf-8")),
        title="Документ корпуса",
        is_corpus=True,
    )
    client.force_login(user)

    response = client.post(
        reverse("similarity:search"), {"query": "сравнение текстов и метрики схожести", "limit": "10"}
    )

    assert response.status_code == 200
    assert "Документ корпуса" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_tc_p_06_export_docx(client, user, media_root):
    """TC-P-06: экспорт результата в DOCX создаёт непустой файл."""
    client.force_login(user)
    client.post(reverse("similarity:compare"), {"left_text": TEXT_SIMILAR, "right_text": TEXT_SIMILAR})
    comparison = Comparison.objects.latest("created_at")

    client.post(reverse("reports:create", args=[comparison.pk]), {"format": "docx"})
    report = GeneratedReport.objects.latest("created_at")

    assert report.format == "docx"
    assert report.file.size > 0
    with report.file.open("rb") as handle:
        assert handle.read(2) == b"PK"


@pytest.mark.django_db
def test_tc_p_07_api_compare(client, user):
    """TC-P-07: API сравнения возвращает 201 и метрики."""
    client.force_login(user)
    response = client.post(
        reverse("api:compare"),
        {"left": TEXT_SIMILAR, "right": TEXT_OTHER},
        content_type="application/json",
    )

    payload = response.json()
    assert response.status_code == 201
    assert "scores" in payload
    assert 0.0 <= payload["scores"]["cosine"] <= 1.0
