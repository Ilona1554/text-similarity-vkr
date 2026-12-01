"""Смоук-тесты страниц: все маршруты отвечают 200 и используют общий шаблон."""
import pytest
from django.urls import reverse

HOME = reverse("core:home")
HEALTH = reverse("core:health")
HELP = reverse("core:help")
FEEDBACK = reverse("core:feedback")
LOGIN = reverse("accounts:login")

PUBLIC_PAGES = [
    HOME,
    HELP,
    FEEDBACK,
    reverse("similarity:compare"),
    reverse("similarity:search"),
    reverse("similarity:history"),
    reverse("documents:list"),
    reverse("documents:upload"),
    reverse("ml:dataset_upload"),
    reverse("ml:train"),
    reverse("ml:model_list"),
    reverse("ml:metrics"),
]


@pytest.mark.django_db
@pytest.mark.parametrize("url", PUBLIC_PAGES)
def test_public_pages_return_200(client, url):
    response = client.get(url)
    assert response.status_code == 200
    assert b"TextSim" in response.content


@pytest.mark.django_db
def test_home_contains_service_description(client):
    response = client.get(HOME)
    content = response.content.decode("utf-8")
    assert "Сервис анализа схожести текстов" in content
    assert "Проверка пары" in content


@pytest.mark.django_db
def test_health_endpoint_returns_ok(client):
    response = client.get(HEALTH)
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.django_db
def test_login_page_available(client):
    response = client.get(LOGIN)
    assert response.status_code == 200
    assert "Вход в систему" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_feedback_form_saves_message(client):
    from core.models import Feedback

    response = client.post(
        FEEDBACK,
        {
            "name": "Иван",
            "email": "ivan@example.com",
            "subject": "Тестовое обращение",
            "message": "Проверка работы формы обратной связи.",
        },
    )
    assert response.status_code == 302
    assert Feedback.objects.filter(subject="Тестовое обращение").exists()


@pytest.mark.django_db
def test_feedback_form_rejects_empty_message(client):
    from core.models import Feedback

    response = client.post(FEEDBACK, {"name": "Иван", "email": "ivan@example.com", "subject": "", "message": ""})
    assert response.status_code == 200
    assert Feedback.objects.count() == 0
