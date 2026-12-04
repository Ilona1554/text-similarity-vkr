"""Негативное тестирование: некорректные данные и операции (TC-N)."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from documents.models import Document
from ml.models import Dataset, MLModel
from similarity.models import Comparison


@pytest.mark.django_db
def test_tc_n_01_upload_executable_rejected(client, user):
    """TC-N-01: исполняемый файл не принимается."""
    client.force_login(user)
    response = client.post(
        reverse("documents:upload"), {"file": SimpleUploadedFile("virus.exe", b"MZ")}
    )

    assert response.status_code == 200
    assert Document.objects.count() == 0
    assert "Неподдерживаемый формат" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_tc_n_02_upload_empty_file_rejected(client, user):
    """TC-N-02: пустой файл отклоняется."""
    client.force_login(user)
    response = client.post(
        reverse("documents:upload"), {"file": SimpleUploadedFile("empty.txt", b"")}
    )

    assert response.status_code == 200
    assert Document.objects.count() == 0


@pytest.mark.django_db
def test_tc_n_03_corrupted_docx_rejected(client, user):
    """TC-N-03: повреждённый DOCX даёт понятную ошибку."""
    client.force_login(user)
    response = client.post(
        reverse("documents:upload"), {"file": SimpleUploadedFile("broken.docx", b"not a docx")}
    )

    assert response.status_code == 200
    assert Document.objects.count() == 0
    assert "Не удалось прочитать" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_tc_n_04_scanned_pdf_rejected(client, user):
    """TC-N-04: PDF без текстового слоя отклоняется с пояснением."""
    from tests.factories import build_pdf

    client.force_login(user)
    response = client.post(
        reverse("documents:upload"), {"file": SimpleUploadedFile("scan.pdf", build_pdf(text=""))}
    )

    assert response.status_code == 200
    assert "текстовый слой" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_tc_n_05_short_texts_rejected(client, user):
    """TC-N-05: слишком короткие тексты не сравниваются."""
    client.force_login(user)
    response = client.post(
        reverse("similarity:compare"), {"left_text": "коротко", "right_text": "тоже"}
    )

    assert response.status_code == 200
    assert Comparison.objects.count() == 0
    assert "не менее 30 символов" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_tc_n_06_dataset_with_wrong_columns_rejected(client, analyst):
    """TC-N-06: CSV без обязательных колонок не принимается."""
    client.force_login(analyst)
    response = client.post(
        reverse("ml:dataset_upload"),
        {"name": "Плохой набор", "file": SimpleUploadedFile("bad.csv", b"a,b,c\n1,2,3\n")},
    )

    assert response.status_code == 200
    assert Dataset.objects.filter(name="Плохой набор").count() == 0
    assert "text1" in response.content.decode("utf-8")


@pytest.mark.django_db
def test_tc_n_07_invalid_model_file_rejected(client, admin, media_root):
    """TC-N-07: файл, не являющийся моделью, не принимается (дефект B-01)."""
    client.force_login(admin)
    response = client.post(
        reverse("ml:model_upload"),
        {
            "name": "Битый файл",
            "kind": MLModel.Kind.BASELINE,
            "file": SimpleUploadedFile("fake.pkl", b"this is not a model"),
        },
    )

    assert response.status_code == 200
    assert MLModel.objects.count() == 0
    assert "не удалось прочитать как модель" in response.content.decode("utf-8").lower()


@pytest.mark.django_db
def test_tc_n_08_foreign_document_is_hidden(client, user, other_user):
    """TC-N-08: чужой документ недоступен по прямой ссылке."""
    from documents.services import ingest_document
    from tests.factories import TEXT_SIMILAR

    document = ingest_document(
        user=other_user,
        uploaded_file=SimpleUploadedFile("foreign.txt", TEXT_SIMILAR.encode("utf-8")),
        title="Чужой",
    )
    client.force_login(user)

    assert client.get(reverse("documents:detail", args=[document.pk])).status_code == 404
