"""Тесты обращений: просмотр пользователем и обработка администратором."""
from __future__ import annotations

import pytest
from django.urls import reverse

from core.models import AuditLog, Feedback


@pytest.fixture
def feedback_entry(db, user):
    return Feedback.objects.create(
        user=user,
        name="Иван",
        email="ivan@example.com",
        subject="Не работает загрузка PDF",
        message="При загрузке скана появляется ошибка.",
    )


@pytest.mark.django_db
def test_feedback_page_has_no_contacts_block(client, user):
    client.force_login(user)
    html = client.get(reverse("core:feedback")).content.decode("utf-8")

    assert "Контакты подразделения" not in html
    assert "Мои обращения" in html


@pytest.mark.django_db
def test_user_sees_only_own_feedback(client, user, other_user):
    Feedback.objects.create(
        user=user, name="Иван", email="ivan@example.com", subject="Моё обращение", message="Текст"
    )
    Feedback.objects.create(
        user=other_user, name="Пётр", email="petr@example.com", subject="Чужое обращение", message="Текст"
    )
    client.force_login(user)

    html = client.get(reverse("core:my_feedback")).content.decode("utf-8")

    assert "Моё обращение" in html
    assert "Чужое обращение" not in html


@pytest.mark.django_db
def test_my_feedback_shows_admin_response(client, user, feedback_entry):
    feedback_entry.status = Feedback.Status.CLOSED
    feedback_entry.response = "Проверьте текстовый слой PDF."
    feedback_entry.save()
    client.force_login(user)

    html = client.get(reverse("core:my_feedback")).content.decode("utf-8")

    assert "Проверьте текстовый слой PDF." in html


@pytest.mark.django_db
def test_admin_opens_feedback_list(client, admin, feedback_entry):
    client.force_login(admin)
    response = client.get(reverse("core:feedback_list"))

    assert response.status_code == 200
    assert "Не работает загрузка PDF" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_admin_marks_feedback_closed(client, admin, feedback_entry):
    client.force_login(admin)
    response = client.post(
        reverse("core:feedback_detail", args=[feedback_entry.pk]),
        {"status": Feedback.Status.CLOSED, "response": "Ответ отправлен пользователю."},
    )

    feedback_entry.refresh_from_db()
    assert response.status_code == 302
    assert feedback_entry.status == Feedback.Status.CLOSED
    assert feedback_entry.processed_at is not None
    assert feedback_entry.response == "Ответ отправлен пользователю."
    assert AuditLog.objects.filter(action="feedback.process").exists()


@pytest.mark.django_db
def test_user_cannot_open_feedback_admin_pages(client, user, feedback_entry):
    client.force_login(user)

    assert client.get(reverse("core:feedback_list")).status_code == 403
    assert client.get(reverse("core:feedback_detail", args=[feedback_entry.pk])).status_code == 403
