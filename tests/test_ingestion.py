"""Тесты сохранения документов: валидация, нарезка на фрагменты, доступ."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from accounts.models import User
from documents.models import Document, DocumentChunk
from documents.services import (
    MAX_FILE_SIZE,
    find_duplicate,
    ingest_document,
    validate_upload,
    visible_documents,
)
from documents.services import ingestion as ingestion_module

TEXT = (
    "Проверка текстовых документов на заимствования является важной задачей. "
    "Сервис сравнивает пары текстов и ищет совпадения по корпусу. "
    "Результат проверки сохраняется в истории и выгружается в отчёт. "
) * 12


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="student", password="test-password", role=User.Role.USER
    )


@pytest.fixture
def analyst(db):
    return User.objects.create_user(
        username="expert", password="test-password", role=User.Role.ANALYST
    )


def upload(name: str = "work.txt", content: bytes = TEXT.encode("utf-8")):
    return SimpleUploadedFile(name, content, content_type="text/plain")


@pytest.mark.django_db
def test_ingest_creates_document_with_text_and_stats(user):
    document = ingest_document(user=user, uploaded_file=upload(), title="Курсовая работа")

    assert document.pk is not None
    assert document.title == "Курсовая работа"
    assert document.status == Document.Status.EXTRACTED
    assert document.word_count > 0
    assert document.sentence_count > 0
    assert document.content_hash
    assert document.content.startswith("Проверка текстовых документов")


@pytest.mark.django_db
def test_ingest_creates_chunks_with_offsets(user):
    document = ingest_document(user=user, uploaded_file=upload())

    chunks = document.chunks.order_by("index")
    assert chunks.count() > 1
    assert chunks.first().index == 0
    assert all(chunk.text for chunk in chunks)
    assert all(chunk.char_start < chunk.char_end for chunk in chunks)


@pytest.mark.django_db
def test_ingest_uses_filename_as_default_title(user):
    document = ingest_document(user=user, uploaded_file=upload("глава_2.txt"))
    assert document.title == "глава_2"


@pytest.mark.django_db
def test_ingest_rejects_empty_file(user):
    with pytest.raises(ValidationError):
        ingest_document(user=user, uploaded_file=upload(content=b""))


@pytest.mark.django_db
def test_ingest_rejects_unsupported_extension(user):
    with pytest.raises(ValidationError):
        ingest_document(user=user, uploaded_file=upload("script.exe", b"MZ"))


@pytest.mark.django_db
def test_ingest_rejects_file_over_limit(user, monkeypatch):
    monkeypatch.setattr(ingestion_module, "MAX_FILE_SIZE", 10)
    with pytest.raises(ValidationError) as error:
        validate_upload(upload(content=b"x" * 50))
    assert "превышает" in str(error.value)


def test_max_file_size_is_25_mb():
    assert MAX_FILE_SIZE == 25 * 1024 * 1024


@pytest.mark.django_db
def test_find_duplicate_detects_same_content(user):
    document = ingest_document(user=user, uploaded_file=upload())
    assert find_duplicate(user, document.content_hash) == document
    assert find_duplicate(user, "other-hash") is None


@pytest.mark.django_db
def test_visible_documents_respects_roles(user, analyst):
    own = ingest_document(user=user, uploaded_file=upload("own.txt"))
    other = ingest_document(user=analyst, uploaded_file=upload("other.txt"))

    user_documents = list(visible_documents(user))
    analyst_documents = list(visible_documents(analyst))

    assert own in user_documents
    assert other not in user_documents
    assert own in analyst_documents and other in analyst_documents


@pytest.mark.django_db
def test_ingest_sets_corpus_flag(user):
    document = ingest_document(user=user, uploaded_file=upload(), is_corpus=True)
    assert Document.objects.get(pk=document.pk).is_corpus is True


@pytest.mark.django_db
def test_chunks_have_unique_index_per_document(user):
    document = ingest_document(user=user, uploaded_file=upload())
    indexes = list(DocumentChunk.objects.filter(document=document).values_list("index", flat=True))
    assert len(indexes) == len(set(indexes))
