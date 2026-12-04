"""Тесты журнала действий и построчных метрик обучения."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from accounts.models import User
from core.models import AuditLog
from documents.services import ingest_document
from ml.models import Dataset, TrainingRun
from tests.factories import TEXT_SIMILAR


@pytest.mark.django_db
def test_login_is_written_to_audit_log(client):
    user = User.objects.create_user(username="auditor", password="strong-password-123")
    client.post(
        "/accounts/login/", {"username": "auditor", "password": "strong-password-123"}
    )

    entry = AuditLog.objects.get(action="auth.login")
    assert entry.user_id == user.pk
    assert entry.object_type == "User"


@pytest.mark.django_db
def test_document_upload_is_written_to_audit_log(client, user, media_root):
    client.force_login(user)
    client.post(
        "/documents/upload/",
        {"file": SimpleUploadedFile("audit.txt", TEXT_SIMILAR.encode("utf-8"))},
    )

    assert AuditLog.objects.filter(action="document.upload").exists()


@pytest.mark.django_db
def test_training_writes_metric_rows(tmp_path, media_root, monkeypatch, admin):
    from django.core.files.uploadedfile import InMemoryUploadedFile
    import io

    from ml.services import _train_worker

    rows = ["text1,text2,label"]
    for index in range(40):
        if index % 2:
            rows.append(f"текст проверка {index},текст проверка {index} пересказ,1")
        else:
            rows.append(f"погода море {index},бухгалтерский учет {index},0")

    dataset = Dataset.objects.create(name="metric-set", slug="", rows=40, is_active=True)
    dataset.file.save(
        "metric.csv",
        SimpleUploadedFile("metric.csv", "\n".join(rows).encode("utf-8")),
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
    assert run.metric_rows.count() >= 5
    names = set(run.metric_rows.values_list("name", flat=True))
    assert {"accuracy", "f1", "roc_auc"}.issubset(names)
