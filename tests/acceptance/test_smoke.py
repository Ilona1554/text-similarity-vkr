"""Смоук-тестирование: приложение стартует и выполняет основные функции (TC-S)."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse

from documents.models import Document
from similarity.models import Comparison
from tests.factories import TEXT_SIMILAR


def test_tc_s_01_project_check() -> None:
    """TC-S-01: системная проверка Django не находит ошибок."""
    call_command("check", verbosity=0)


@pytest.mark.django_db
def test_tc_s_02_migrations_are_consistent() -> None:
    """TC-S-02: нет неприменённых изменений моделей."""
    try:
        call_command("makemigrations", dry_run=True, check=True, verbosity=0)
    except SystemExit:  # pragma: no cover - сработает только при расхождении моделей
        pytest.fail("Есть модели без миграций")


@pytest.mark.django_db
def test_tc_s_03_health_endpoint(client):
    """TC-S-03: health-check отвечает ok."""
    response = client.get(reverse("core:health"))
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.django_db
def test_tc_s_04_login_all_roles(client, user, analyst, admin):
    """TC-S-04: все три роли входят в систему."""
    for account in (user, analyst, admin):
        client.logout()
        response = client.post(
            reverse("accounts:login"),
            {"username": account.username, "password": "strong-password-123"},
            follow=True,
        )
        assert response.status_code == 200
        assert response.context["user"].is_authenticated


@pytest.mark.django_db
def test_tc_s_05_home_and_navigation(client, admin):
    """TC-S-05: главная открывается, меню содержит 13 пунктов."""
    client.force_login(admin)
    response = client.get(reverse("core:home"))
    content = response.content.decode("utf-8")

    assert response.status_code == 200
    assert len(response.context["nav_items"]) == 13
    assert "Сервис анализа схожести текстов" in content


@pytest.mark.django_db
def test_tc_s_06_end_to_end_scenario(client, user, media_root):
    """TC-S-06: загрузка → сравнение → результат → история."""
    client.force_login(user)

    client.post(
        reverse("documents:upload"),
        {"title": "Сквозной документ", "file": SimpleUploadedFile("e2e.txt", TEXT_SIMILAR.encode("utf-8"))},
    )
    document = Document.objects.get(title="Сквозной документ")

    response = client.post(
        reverse("similarity:compare"),
        {"left_document": document.pk, "right_text": TEXT_SIMILAR},
        follow=True,
    )
    assert response.status_code == 200
    assert "Результат проверки" in response.content.decode("utf-8")

    history = client.get(reverse("similarity:history"))
    assert "Сквозной документ" in history.content.decode("utf-8")
    assert Comparison.objects.count() == 1
