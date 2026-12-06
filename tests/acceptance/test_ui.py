"""Интерфейсное (GUI/UI) и usability-тестирование (TC-U)."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from documents.services import ingest_document
from tests.factories import TEXT_SIMILAR

PAGES_FOR_ADMIN = [
    ("core:home", None),
    ("documents:list", None),
    ("documents:upload", None),
    ("similarity:compare", None),
    ("similarity:search", None),
    ("similarity:history", None),
    ("ml:dataset_list", None),
    ("ml:train", None),
    ("ml:model_list", None),
    ("ml:metrics", None),
    ("reports:list", None),
    ("accounts:profile", None),
    ("core:admin_dashboard", None),
    ("core:help", None),
    ("core:feedback", None),
]


@pytest.mark.django_db
def test_tc_u_01_viewport_meta(client):
    """TC-U-01: в шаблоне задан viewport для мобильных устройств."""
    html = client.get(reverse("core:home")).content.decode("utf-8")
    assert 'name="viewport"' in html
    assert "width=device-width" in html


@pytest.mark.django_db
def test_tc_u_02_menu_has_thirteen_items(client, admin):
    """TC-U-02: верхнее/боковое меню содержит не менее 10 пунктов (факт — 13)."""
    client.force_login(admin)
    response = client.get(reverse("core:home"))
    assert len(response.context["nav_items"]) == 15


@pytest.mark.django_db
def test_tc_u_03_breadcrumbs_present(client, user):
    """TC-U-03: на внутренних страницах есть «хлебные крошки»."""
    client.force_login(user)
    for url in (reverse("documents:list"), reverse("similarity:history"), reverse("core:help")):
        html = client.get(url).content.decode("utf-8")
        assert 'aria-label="breadcrumb"' in html
        assert "breadcrumb-item" in html


@pytest.mark.django_db
def test_tc_u_04_forbidden_page_is_readable(client, user):
    """TC-U-04: при отказе в доступе показывается понятная страница 403."""
    client.force_login(user)
    response = client.get(reverse("core:admin_dashboard"))

    html = response.content.decode("utf-8")
    assert response.status_code == 403
    assert "Недостаточно прав" in html
    assert "На главную" in html


@pytest.mark.django_db
def test_tc_u_05_user_input_is_escaped(client, user):
    """TC-U-05: пользовательский ввод экранируется (защита от XSS)."""
    ingest_document(
        user=user,
        uploaded_file=SimpleUploadedFile("xss.txt", TEXT_SIMILAR.encode("utf-8")),
        title='<script>alert("xss")</script>',
    )
    client.force_login(user)

    html = client.get(reverse("documents:list")).content.decode("utf-8")
    assert '<script>alert("xss")</script>' not in html
    assert "&lt;script&gt;" in html


@pytest.mark.django_db
def test_tc_u_06_active_menu_item_is_highlighted(client, user):
    """TC-U-06: текущий раздел выделен в меню."""
    client.force_login(user)
    html = client.get(reverse("similarity:history")).content.decode("utf-8")
    assert 'nav-link active' in html


@pytest.mark.django_db
def test_tc_u_07_all_pages_open_for_admin(client, admin):
    """TC-U-07: все страницы открываются без ошибок 5xx."""
    client.force_login(admin)
    for name, _ in PAGES_FOR_ADMIN:
        response = client.get(reverse(name))
        assert response.status_code == 200, f"{name}: {response.status_code}"
