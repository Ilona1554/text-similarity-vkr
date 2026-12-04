"""Тесты прав доступа и экранов ML-раздела."""
from __future__ import annotations

import numpy as np
import pytest
from django.core.files.base import ContentFile
from django.urls import reverse

from accounts.models import User
from ml.models import Dataset, MLModel, TrainingRun
from ml.services import predict_pair


@pytest.fixture
def user(db):
    return User.objects.create_user(username="student", password="strong-password-123")


@pytest.fixture
def analyst(db):
    return User.objects.create_user(
        username="analyst", password="strong-password-123", role=User.Role.ANALYST
    )


@pytest.fixture
def admin(db):
    return User.objects.create_user(
        username="boss", password="strong-password-123", role=User.Role.ADMIN
    )


@pytest.fixture
def dataset(db):
    return Dataset.objects.create(name="Тестовый набор", slug="ru", rows=100, is_active=True)


@pytest.fixture
def media_root(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


# --- доступ ---

@pytest.mark.django_db
def test_ml_pages_require_login(client):
    for name in ("ml:dataset_list", "ml:train", "ml:model_list", "ml:metrics"):
        response = client.get(reverse(name))
        assert response.status_code == 302
        assert reverse("accounts:login") in response.url


@pytest.mark.django_db
def test_user_cannot_open_training_page(client, user):
    client.force_login(user)
    assert client.get(reverse("ml:train")).status_code == 403


@pytest.mark.django_db
def test_user_cannot_open_datasets_page(client, user):
    client.force_login(user)
    assert client.get(reverse("ml:dataset_list")).status_code == 403


@pytest.mark.django_db
def test_user_can_view_models_and_metrics(client, user):
    client.force_login(user)
    assert client.get(reverse("ml:model_list")).status_code == 200
    assert client.get(reverse("ml:metrics")).status_code == 200


@pytest.mark.django_db
def test_analyst_can_open_datasets_but_not_training(client, analyst):
    client.force_login(analyst)
    assert client.get(reverse("ml:dataset_list")).status_code == 200
    assert client.get(reverse("ml:train")).status_code == 403


@pytest.mark.django_db
def test_admin_can_open_training_page(client, admin, dataset):
    client.force_login(admin)
    assert client.get(reverse("ml:train")).status_code == 200


@pytest.mark.django_db
def test_navigation_hides_admin_items_from_user(client, user):
    client.force_login(user)
    content = client.get(reverse("core:home")).content.decode("utf-8")
    assert "Обучение модели" not in content
    assert "Администрирование" not in content
    assert "Модели" in content


# --- загрузка данных ---

@pytest.mark.django_db
def test_analyst_uploads_csv_dataset(client, analyst):
    client.force_login(analyst)
    rows = ["text1,text2,label"]
    for index in range(30):
        rows.append(f"текст {index},текст {index} пересказ,{index % 2}")
    payload = {
        "name": "Свой набор",
        "description": "Проверка загрузки",
        "file": ContentFile("\n".join(rows).encode("utf-8"), name="dataset.csv"),
    }

    response = client.post(reverse("ml:dataset_upload"), payload, follow=True)

    assert response.status_code == 200
    dataset = Dataset.objects.get(name="Свой набор")
    assert dataset.rows == 30
    assert dataset.source == Dataset.Source.UPLOAD
    assert dataset.slug == ""


@pytest.mark.django_db
def test_dataset_upload_rejects_wrong_columns(client, analyst):
    client.force_login(analyst)
    payload = {
        "name": "Плохой набор",
        "file": ContentFile(b"a,b,c\n1,2,3\n", name="bad.csv"),
    }

    response = client.post(reverse("ml:dataset_upload"), payload)

    assert response.status_code == 200
    assert Dataset.objects.filter(name="Плохой набор").count() == 0
    assert "text1" in response.content.decode("utf-8")


# --- запуск обучения ---

@pytest.mark.django_db
def test_admin_starts_training(client, admin, dataset, monkeypatch):
    started: list[int] = []
    monkeypatch.setattr("ml.views.start_training", lambda run: started.append(run.pk))

    client.force_login(admin)
    response = client.post(
        reverse("ml:train"), {"dataset": dataset.pk, "model_kind": "lexical"}
    )

    assert response.status_code == 302
    run = TrainingRun.objects.latest("started_at")
    assert run.params["model_kind"] == "lexical"
    assert run.status == TrainingRun.Status.PENDING
    assert started == [run.pk]


@pytest.mark.django_db
def test_admin_cannot_start_second_training(client, admin, dataset, monkeypatch):
    monkeypatch.setattr("ml.views.start_training", lambda run: None)
    TrainingRun.objects.create(
        dataset=dataset, status=TrainingRun.Status.RUNNING, params={"model_kind": "lexical"}
    )

    client.force_login(admin)
    response = client.post(
        reverse("ml:train"), {"dataset": dataset.pk, "model_kind": "lexical"}, follow=True
    )

    assert response.status_code == 200
    assert TrainingRun.objects.count() == 1


@pytest.mark.django_db
def test_admin_cannot_start_training_while_pending(client, admin, dataset, monkeypatch):
    """Дефект B-05: в очереди (pending) тоже считается незавершённым обучением."""
    monkeypatch.setattr("ml.views.start_training", lambda run: None)
    TrainingRun.objects.create(
        dataset=dataset, status=TrainingRun.Status.PENDING, params={"model_kind": "lexical"}
    )

    client.force_login(admin)
    response = client.post(
        reverse("ml:train"), {"dataset": dataset.pk, "model_kind": "lexical"}, follow=True
    )

    assert response.status_code == 200
    assert TrainingRun.objects.count() == 1


@pytest.mark.django_db
def test_run_status_endpoint_returns_json(client, admin, dataset, monkeypatch):
    monkeypatch.setattr("ml.views.start_training", lambda run: None)
    client.force_login(admin)
    client.post(reverse("ml:train"), {"dataset": dataset.pk, "model_kind": "lexical"})
    run = TrainingRun.objects.latest("started_at")

    response = client.get(reverse("ml:run_status", args=[run.pk]))

    assert response.status_code == 200
    assert response.json()["status"] == TrainingRun.Status.PENDING


@pytest.mark.django_db
def test_run_status_is_admin_only(client, analyst, dataset):
    run = TrainingRun.objects.create(dataset=dataset, params={})
    client.force_login(analyst)
    assert client.get(reverse("ml:run_status", args=[run.pk])).status_code == 403


# --- модели ---

@pytest.mark.django_db
def test_only_admin_can_activate_model(client, user, analyst, admin):
    first = MLModel.objects.create(name="m1", version="1", is_active=True)
    second = MLModel.objects.create(name="m2", version="1", is_active=False)
    url = reverse("ml:model_activate", args=[second.pk])

    client.force_login(analyst)
    assert client.post(url).status_code == 403

    client.force_login(admin)
    assert client.post(url).status_code == 302

    first.refresh_from_db()
    second.refresh_from_db()
    assert second.is_active is True
    assert first.is_active is False


@pytest.mark.django_db
def test_predict_pair_returns_none_without_active_model():
    probability, model = predict_pair("первый текст", "второй текст")
    assert probability is None
    assert model is None


@pytest.mark.django_db
def test_predict_pair_uses_active_model(media_root, monkeypatch):
    record = MLModel.objects.create(
        name="stub", version="1", kind=MLModel.Kind.BASELINE, is_active=True
    )
    record.file.save("stub.pkl", ContentFile(b"not-a-real-model"), save=True)

    class StubModel:
        def predict_proba(self, matrix):
            return np.array([[0.2, 0.8]])

    monkeypatch.setattr("ml.services.load_model", lambda path: StubModel())

    probability, model = predict_pair("первый текст", "второй текст")

    assert probability == pytest.approx(0.8)
    assert model is not None and model.pk == record.pk


@pytest.mark.django_db
def test_compare_stores_model_probability(client, user, monkeypatch):
    monkeypatch.setattr("ml.services.predict_pair", lambda left, right: (0.93, None))

    from similarity.models import Comparison

    client.force_login(user)
    left = "Проверка текстовых документов на заимствования включает сравнение пар текстов."
    client.post(reverse("similarity:compare"), {"left_text": left, "right_text": left})

    comparison = Comparison.objects.latest("created_at")
    assert comparison.probability == pytest.approx(0.93)


@pytest.mark.django_db
def test_training_worker_trains_custom_dataset(tmp_path, media_root, monkeypatch, admin):
    """Полный путь обучения: CSV → фоновая функция → модель в файле → запись в БД."""
    from django.core.files.uploadedfile import SimpleUploadedFile

    from ml.services import _train_worker

    rows = ["text1,text2,label"]
    for index in range(40):
        if index % 2:
            rows.append(f"проверка текстов документ {index},проверка текстов документ {index} пересказ,1")
        else:
            rows.append(f"погода море пляж {index},бухгалтерский учет проводки {index},0")

    dataset = Dataset.objects.create(name="tiny-set", slug="", rows=40, is_active=True)
    dataset.file.save(
        "tiny.csv",
        SimpleUploadedFile("tiny.csv", "\n".join(rows).encode("utf-8")),
        save=True,
    )

    run = TrainingRun.objects.create(
        dataset=dataset, params={"model_kind": "lexical"}, created_by=admin
    )

    monkeypatch.setattr("ml.services.PROJECT_ROOT", tmp_path)
    monkeypatch.setattr("ml.services.close_old_connections", lambda: None)
    _train_worker(run.pk)

    run.refresh_from_db()
    assert run.status == TrainingRun.Status.DONE
    assert run.model is not None
    assert run.metrics["accuracy"] >= 0.9
    assert (tmp_path / f"model_custom_{run.pk}.pkl").exists()
    assert not (tmp_path / "model1.pkl").exists()  # каноническая модель не перезаписана
    assert MLModel.objects.filter(is_active=True).count() == 1

