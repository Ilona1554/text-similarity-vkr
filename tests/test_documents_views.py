"""Тесты страниц раздела документов."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from accounts.models import User
from documents.models import Document
from documents.services import ingest_document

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
