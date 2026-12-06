"""Тесты личного кабинета, панели администратора, отчётов и API."""
from __future__ import annotations

import io
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from accounts.models import User
from documents.services import ingest_document
from reports.models import GeneratedReport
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


@pytest.fixture
def admin(db):
    return User.objects.create_user(
        username="boss", password="strong-password-123", role=User.Role.ADMIN
    )


@pytest.fixture
def media_root(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


# --- личный кабинет ---

@pytest.mark.django_db
def test_profile_requires_login(client):
    response = client.get(reverse("accounts:profile"))
    assert response.status_code == 302


@pytest.mark.django_db
def test_profile_shows_statistics(client, user):
    client.force_login(user)
    ingest_document(
        user=user, uploaded_file=SimpleUploadedFile("a.txt", LEFT.encode("utf-8")), title="Документ"
    )
    response = client.get(reverse("accounts:profile"))
    content = response.content.decode("utf-8")

    assert response.status_code == 200
    assert "Личный кабинет" in content
    assert "Документ" in content


@pytest.mark.django_db
def test_profile_updates_user_data(client, user):
    client.force_login(user)
    response = client.post(
        reverse("accounts:profile"),
        {
            "first_name": "Иван",
            "last_name": "Иванов",
            "email": "ivan@example.com",
            "organization": "ООО Пример",
            "position": "Студент",
        },
        follow=True,
    )

    user.refresh_from_db()
    assert response.status_code == 200
    assert user.first_name == "Иван"
    assert user.email == "ivan@example.com"


# --- панель администратора ---

@pytest.mark.django_db
def test_admin_dashboard_forbidden_for_user(client, user):
    client.force_login(user)
    assert client.get(reverse("core:admin_dashboard")).status_code == 403


@pytest.mark.django_db
def test_admin_dashboard_opens_for_admin(client, admin, user):
    client.force_login(admin)
    response = client.get(reverse("core:admin_dashboard"))
    content = response.content.decode("utf-8")

    assert response.status_code == 200
    assert "Панель администратора" in content
    assert "Пользователи" in content


# --- отчёты ---

@pytest.mark.django_db
def test_create_docx_report(client, user, media_root):
    comparison = compare_and_save(owner=user, left_text=LEFT, right_text=RIGHT)
    client.force_login(user)

    response = client.post(reverse("reports:create", args=[comparison.pk]), {"format": "docx"})

    report = GeneratedReport.objects.get(owner=user)
    assert response.status_code == 302
    assert report.format == "docx"
    assert report.file.name.endswith(".docx")
    assert report.file.size > 0


@pytest.mark.django_db
def test_create_xlsx_report(client, user, media_root):
    comparison = compare_and_save(owner=user, left_text=LEFT, right_text=LEFT)
    client.force_login(user)

    client.post(reverse("reports:create", args=[comparison.pk]), {"format": "xlsx"})

    report = GeneratedReport.objects.get(owner=user)
    assert report.format == "xlsx"
    assert report.file.size > 0


@pytest.mark.django_db
def test_report_download_returns_file(client, user, media_root):
    comparison = compare_and_save(owner=user, left_text=LEFT, right_text=LEFT)
    client.force_login(user)
    client.post(reverse("reports:create", args=[comparison.pk]), {"format": "docx"})
    report = GeneratedReport.objects.get(owner=user)

    response = client.get(reverse("reports:download", args=[report.pk]))

    assert response.status_code == 200
    assert response["Content-Disposition"].startswith("attachment")
    payload = b"".join(response.streaming_content)
    assert payload.startswith(b"PK")  # DOCX — это zip-архив


@pytest.mark.django_db
def test_report_download_rebuilds_missing_file(client, user, media_root):
    """После перезапуска на free-tier файл теряется — отчёт должен собраться заново."""
    comparison = compare_and_save(owner=user, left_text=LEFT, right_text=LEFT)
    client.force_login(user)
    client.post(reverse("reports:create", args=[comparison.pk]), {"format": "docx"})
    report = GeneratedReport.objects.get(owner=user)
    Path(report.file.path).unlink()

    response = client.get(reverse("reports:download", args=[report.pk]))

    assert response.status_code == 200
    assert b"".join(response.streaming_content).startswith(b"PK")
    report.refresh_from_db()
    assert report.file.storage.exists(report.file.name)


@pytest.mark.django_db
def test_foreign_comparison_report_is_forbidden(client, user, other_user, media_root):
    comparison = compare_and_save(owner=other_user, left_text=LEFT, right_text=LEFT)
    client.force_login(user)

    response = client.post(reverse("reports:create", args=[comparison.pk]), {"format": "docx"})

    assert response.status_code == 403
    assert GeneratedReport.objects.count() == 0


@pytest.mark.django_db
def test_reports_link_is_visible_in_navigation(client, user):
    """Кнопка перехода к отчётам должна быть видна в меню (замечание по UX)."""
    client.force_login(user)
    html = client.get(reverse("core:home")).content.decode("utf-8")

    assert reverse("reports:list") in html
    assert "Архив отчётов" in html


@pytest.mark.django_db
def test_history_has_export_buttons(client, user, media_root):
    comparison = compare_and_save(owner=user, left_text=LEFT, right_text=LEFT)
    client.force_login(user)

    html = client.get(reverse("similarity:history")).content.decode("utf-8")

    assert reverse("reports:create", args=[comparison.pk]) in html
    assert "DOCX" in html and "XLSX" in html


@pytest.mark.django_db
def test_reports_list_shows_own_reports(client, user, media_root):
    comparison = compare_and_save(owner=user, left_text=LEFT, right_text=LEFT)
    client.force_login(user)
    client.post(reverse("reports:create", args=[comparison.pk]), {"format": "docx"})

    response = client.get(reverse("reports:list"))

    assert response.status_code == 200
    assert "DOCX" in response.content.decode("utf-8")


# --- API ---

@pytest.mark.django_db
def test_api_compare_requires_auth(client):
    response = client.post(
        reverse("api:compare"), {"left": LEFT, "right": RIGHT}, content_type="application/json"
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_api_compare_returns_metrics(client, user):
    client.force_login(user)
    response = client.post(
        reverse("api:compare"),
        {"left": LEFT, "right": LEFT},
        content_type="application/json",
    )

    payload = response.json()
    assert response.status_code == 201
    assert payload["verdict"] == Comparison.Verdict.DUPLICATE
    assert payload["scores"]["cosine"] == pytest.approx(1.0, abs=1e-6)
    assert payload["fragments"] >= 1


@pytest.mark.django_db
def test_api_compare_validates_text_length(client, user):
    client.force_login(user)
    response = client.post(
        reverse("api:compare"), {"left": "коротко", "right": "тоже"}, content_type="application/json"
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_api_search_finds_document(client, user):
    ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("corpus.txt", LEFT.encode("utf-8")),
        title="Документ корпуса",
        is_corpus=True,
    )
    client.force_login(user)

    response = client.post(
        reverse("api:search"),
        {"query": "сравнение текстов и метрики схожести", "limit": 5},
        content_type="application/json",
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["results"][0]["title"] == "Документ корпуса"
