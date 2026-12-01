"""Валидация и сохранение загруженных документов."""
from __future__ import annotations

from pathlib import Path

from django.core.exceptions import ValidationError
from django.db import transaction

from documents.models import Document, DocumentChunk
from documents.services.extraction import (
    MAX_FILE_SIZE,
    SUPPORTED_EXTENSIONS,
    extract_text,
)
from similarity.textproc import content_hash, split_into_chunks


def validate_upload(uploaded_file) -> str:
    """Проверить расширение, размер и непустоту файла. Возвращает расширение."""
    name = getattr(uploaded_file, "name", "")
    extension = Path(name).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValidationError(
            "Неподдерживаемый формат файла. Допустимы TXT, DOCX и PDF."
        )
    if uploaded_file.size == 0:
        raise ValidationError("Файл пуст.")
    if uploaded_file.size > MAX_FILE_SIZE:
        limit_mb = MAX_FILE_SIZE // (1024 * 1024)
        raise ValidationError(f"Размер файла превышает {limit_mb} МБ.")
    return extension


def find_duplicate(owner, text_hash: str) -> Document | None:
    """Найти документ с тем же содержимым у пользователя."""
    return Document.objects.filter(owner=owner, content_hash=text_hash).first()


@transaction.atomic
def ingest_document(*, user, uploaded_file, title: str = "", is_corpus: bool = False) -> Document:
    """Полный цикл: проверка → извлечение текста → сохранение → нарезка на фрагменты."""
    extension = validate_upload(uploaded_file)

    data = uploaded_file.read()
    uploaded_file.seek(0)

    text = extract_text(uploaded_file.name, data)
    text_hash = content_hash(text)

    document = Document(
        owner=user,
        title=(title or "").strip() or Path(uploaded_file.name).stem,
        file=uploaded_file,
        file_type=extension.lstrip("."),
        size_bytes=len(data),
        content=text,
        content_hash=text_hash,
        status=Document.Status.EXTRACTED,
        is_corpus=is_corpus,
    )
    document.refresh_stats()
    document.save()

    chunks = split_into_chunks(text)
    DocumentChunk.objects.bulk_create(
        [
            DocumentChunk(
                document=document,
                index=number,
                text=chunk["text"],
                char_start=chunk["char_start"],
                char_end=chunk["char_end"],
            )
            for number, chunk in enumerate(chunks)
        ]
    )
    return document


def visible_documents(user):
    """Документы, доступные пользователю: свои либо все для аналитика/администратора."""
    queryset = Document.objects.select_related("owner")
    if getattr(user, "is_analyst_role", False):
        return queryset
    return queryset.filter(owner=user)
