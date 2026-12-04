"""Представления ML-раздела: данные, обучение, модели, метрики."""
from __future__ import annotations

import json
from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ml.forms import DatasetUploadForm, ModelUploadForm, TrainForm
from ml.models import Dataset, MLModel, TrainingRun
from ml.permissions import admin_required, analyst_required, can_manage_datasets, can_train_models
from ml.registry import PROJECT_ROOT
from ml.services import has_running_training, start_training


@login_required
@analyst_required
def dataset_list(request):
    """Список наборов данных для обучения (аналитик и администратор)."""
    datasets = Dataset.objects.select_related("created_by").order_by("-created_at")
    context = {
        "datasets": datasets,
        "can_manage": can_manage_datasets(request.user),
        "total": datasets.count(),
    }
    return render(request, "ml/dataset_list.html", context)


@login_required
@analyst_required
def dataset_upload(request):
    """Загрузка собственного CSV-набора."""
    if request.method == "POST":
        form = DatasetUploadForm(request.POST, request.FILES)
        if form.is_valid():
            dataset = form.save(commit=False)
            dataset.created_by = request.user
            dataset.save()
            messages.success(
                request,
                f"Набор «{dataset.name}» загружен: {dataset.rows} пар. "
                f"Доля пересказов: {dataset.positive_ratio:.2f}.",
            )
            return redirect("ml:dataset_list")
        messages.error(request, "Проверьте файл и заполнение полей.")
    else:
        form = DatasetUploadForm()

    return render(request, "ml/dataset_upload.html", {"form": form})


@login_required
@admin_required
def train(request):
    """Запуск обучения модели (только администратор)."""
    if request.method == "POST":
        form = TrainForm(request.POST)
        if form.is_valid():
            if has_running_training():
                messages.warning(request, "Уже выполняется обучение. Дождитесь завершения.")
                return redirect("ml:train")

            run = TrainingRun.objects.create(
                dataset=form.cleaned_data["dataset"],
                params={"model_kind": form.cleaned_data["model_kind"]},
                status=TrainingRun.Status.PENDING,
                created_by=request.user,
            )
            start_training(run)
            from core.audit import log_action

            log_action(
                request,
                "training.start",
                obj=run,
                details={"model_kind": run.params.get("model_kind")},
            )
            messages.info(
                request,
                f"Обучение #{run.pk} запущено в фоне. Страница обновится автоматически.",
            )
            return redirect("ml:train")
        messages.error(request, "Проверьте параметры обучения.")
    else:
        form = TrainForm()

    runs = TrainingRun.objects.select_related("dataset", "model").order_by("-started_at")[:10]
    active_run = runs[0] if runs and runs[0].status in {
        TrainingRun.Status.PENDING,
        TrainingRun.Status.RUNNING,
    } else None

    context = {
        "form": form,
        "runs": runs,
        "active_run": active_run,
        "can_train": can_train_models(request.user),
    }
    return render(request, "ml/train.html", context)


@login_required
@admin_required
def run_status(request, pk: int):
    """Статус обучения для автообновления страницы."""
    run = get_object_or_404(TrainingRun, pk=pk)
    return JsonResponse(
        {
            "status": run.status,
            "status_display": run.get_status_display(),
            "log": run.log[-1500:],
            "metrics": run.metrics,
            "model_id": run.model_id,
        }
    )


@login_required
def model_list(request):
    """Список обученных и загруженных моделей."""
    models = MLModel.objects.select_related("created_by").order_by("-created_at")
    context = {
        "models": models,
        "active_model": models.filter(is_active=True).first(),
        "can_train": can_train_models(request.user),
        "upload_form": ModelUploadForm(),
    }
    return render(request, "ml/model_list.html", context)


@login_required
@admin_required
@require_POST
def model_activate(request, pk: int):
    """Сделать модель активной (используется при проверках)."""
    model = get_object_or_404(MLModel, pk=pk)
    model.is_active = True
    model.save()
    from core.audit import log_action

    log_action(request, "model.activate", obj=model)
    messages.success(request, f"Активная модель: {model.name} v{model.version}.")
    return redirect("ml:model_list")


@login_required
@admin_required
def model_upload(request):
    """Загрузка готовой модели из файла."""
    if request.method == "POST":
        form = ModelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            model = MLModel(
                name=form.cleaned_data["name"],
                kind=form.cleaned_data["kind"],
                version=f"upload-{MLModel.objects.count() + 1}",
                file=form.cleaned_data["file"],
                metrics={},
                threshold=0.5,
                trained_at=None,
                created_by=request.user,
            )
            model.save()
            messages.success(request, f"Модель «{model.name}» загружена.")
            return redirect("ml:model_list")
        messages.error(request, "Не удалось загрузить модель.")
    else:
        form = ModelUploadForm()

    return render(request, "ml/model_upload.html", {"form": form})


@login_required
def metrics(request):
    """Метрики обученных версий и таблица сравнения."""
    comparison_path = PROJECT_ROOT / "docs" / "model_comparison.json"
    comparison = []
    if comparison_path.exists():
        comparison = json.loads(comparison_path.read_text(encoding="utf-8")).get("rows", [])

    files = {
        "metrics.json": "Лексические признаки (RU)",
        "metrics_embeddings.json": "+ Эмбеддинги (RU)",
        "metrics_mrpc.json": "Контроль: лексические (EN)",
    }
    blocks = []
    for filename, title in files.items():
        path = PROJECT_ROOT / filename
        if path.exists():
            blocks.append(
                {"title": title, "filename": filename, "data": json.loads(Path(path).read_text(encoding="utf-8"))}
            )

    return render(
        request,
        "ml/metrics.html",
        {"blocks": blocks, "comparison": comparison},
    )
