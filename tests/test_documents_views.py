"""Тесты страниц раздела документов."""
from __future__ import annotations

from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from accounts.models import User
from core.models import AuditLog
from documents.models import Document, DocumentChunk
from documents.services import ingest_document
from similarity.service import compare_and_save

TEXT = "Текст документа для проверки загрузки через веб-интерфейс. " * 10


@pytest.fixture
def user(db):
    return User.objects.create_user(username="student", password="strong-password-123")


@pytest.fixture
def other_user(db):
    return User.objects.create_user(username="stranger", password="strong-password-123")


@pytest.mark.django_db
def test_upload_requires_login(client):
    response = client.get(reverse("documents:upload"))
    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


@pytest.mark.django_db
def test_upload_page_opens_for_authenticated_user(client, user):
    client.force_login(user)
    response = client.get(reverse("documents:upload"))
    assert response.status_code == 200
    assert "Загрузка документа" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_upload_creates_document_and_redirects(client, user):
    client.force_login(user)
    payload = {
        "title": "Работа студента",
        "is_corpus": "on",
        "file": SimpleUploadedFile("work.txt", TEXT.encode("utf-8")),
    }
    response = client.post(reverse("documents:upload"), payload)

    document = Document.objects.get(title="Работа студента")
    assert response.status_code == 302
    assert response.url == reverse("documents:detail", args=[document.pk])
    assert document.owner == user
    assert document.is_corpus is True
    assert document.word_count > 0


@pytest.mark.django_db
def test_upload_rejects_wrong_extension(client, user):
    client.force_login(user)
    payload = {"file": SimpleUploadedFile("virus.exe", b"MZ")}
    response = client.post(reverse("documents:upload"), payload)

    assert response.status_code == 200
    assert Document.objects.count() == 0
    assert "Неподдерживаемый формат" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_list_shows_own_documents(client, user):
    client.force_login(user)
    ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("my.txt", TEXT.encode("utf-8")),
        title="Мой документ",
    )
    response = client.get(reverse("documents:list"))
    assert response.status_code == 200
    assert "Мой документ" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_detail_is_not_available_for_foreign_document(client, user, other_user):
    document = ingest_document(
        user=other_user,
        uploaded_file=SimpleUploadedFile("foreign.txt", TEXT.encode("utf-8")),
        title="Чужой документ",
    )
    client.force_login(user)
    response = client.get(reverse("documents:detail", args=[document.pk]))
    assert response.status_code == 404


@pytest.mark.django_db
def test_analyst_toggles_corpus_role(client, analyst):
    document = ingest_document(
        user=analyst,
        uploaded_file=SimpleUploadedFile("source.txt", TEXT.encode("utf-8")),
        title="Источник",
    )
    client.force_login(analyst)

    client.post(reverse("documents:toggle_corpus", args=[document.pk]))
    document.refresh_from_db()
    assert document.is_corpus is True

    client.post(reverse("documents:toggle_corpus", args=[document.pk]))
    document.refresh_from_db()
    assert document.is_corpus is False


@pytest.mark.django_db
def test_user_cannot_toggle_corpus_role(client, user):
    document = ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("own.txt", TEXT.encode("utf-8")),
        title="Свой",
    )
    client.force_login(user)

    response = client.post(reverse("documents:toggle_corpus", args=[document.pk]))

    assert response.status_code == 403
    document.refresh_from_db()
    assert document.is_corpus is False


# --- удаление документов ---

@pytest.mark.django_db
def test_owner_deletes_document_with_chunks_and_file(client, user, media_root):
    document = ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("own.txt", TEXT.encode("utf-8")),
        title="Свой документ",
    )
    file_path = Path(document.file.path)
    assert file_path.exists()
    assert DocumentChunk.objects.filter(document=document).exists()
    client.force_login(user)

    response = client.post(reverse("documents:delete", args=[document.pk]))

    assert response.status_code == 302
    assert response.url == reverse("documents:list")
    assert not Document.objects.filter(pk=document.pk).exists()
    assert not DocumentChunk.objects.filter(document_id=document.pk).exists()
    assert not file_path.exists()


@pytest.mark.django_db
def test_user_cannot_delete_foreign_document(client, user, other_user, media_root):
    document = ingest_document(
        user=other_user,
        uploaded_file=SimpleUploadedFile("foreign.txt", TEXT.encode("utf-8")),
        title="Чужой документ",
    )
    client.force_login(user)

    response = client.post(reverse("documents:delete", args=[document.pk]))

    assert response.status_code == 404
    assert Document.objects.filter(pk=document.pk).exists()


@pytest.mark.django_db
def test_analyst_deletes_foreign_document(client, analyst, user, media_root):
    document = ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("student.txt", TEXT.encode("utf-8")),
        title="Работа студента",
    )
    client.force_login(analyst)

    response = client.post(reverse("documents:delete", args=[document.pk]))

    assert response.status_code == 302
    assert not Document.objects.filter(pk=document.pk).exists()


@pytest.mark.django_db
def test_delete_requires_post(client, user, media_root):
    document = ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("own.txt", TEXT.encode("utf-8")),
        title="Свой документ",
    )
    client.force_login(user)

    response = client.get(reverse("documents:delete", args=[document.pk]))

    assert response.status_code == 405
    assert Document.objects.filter(pk=document.pk).exists()


@pytest.mark.django_db
def test_delete_keeps_comparison_history(client, user, media_root):
    document = ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("own.txt", TEXT.encode("utf-8")),
        title="Свой документ",
    )
    comparison = compare_and_save(
        owner=user,
        left_text=document.content,
        right_text=document.content,
        left_title=document.title,
        right_title=document.title,
        left_document=document,
        right_document=document,
    )
    client.force_login(user)

    client.post(reverse("documents:delete", args=[document.pk]))

    comparison.refresh_from_db()
    assert comparison.left_document is None
    assert comparison.right_document is None
    assert comparison.left_title == "Свой документ"
    assert comparison.left_text.startswith("Текст документа")
    assert AuditLog.objects.filter(action="document.delete").exists()
