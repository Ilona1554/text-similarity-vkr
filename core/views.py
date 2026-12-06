"""Представления служебных разделов: главная, справка, обратная связь, health, админ-панель."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.permissions import admin_required
from core.audit import log_action
from core.forms import FeedbackForm, FeedbackProcessForm
from core.models import Feedback


def home(request):
    """Главная страница: назначение сервиса и краткое описание возможностей."""
    return render(request, "core/home.html")


def help_page(request):
    """Справка по системе."""
    return render(request, "core/help.html")


def feedback(request):
    """Форма обратной связи."""
    if request.method == "POST":
        form = FeedbackForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            if request.user.is_authenticated:
                entry.user = request.user
            entry.save()
            messages.success(request, "Обращение сохранено. Ответ придёт на указанный e-mail.")
            return redirect("core:feedback")
        messages.error(request, "Проверьте правильность заполнения полей.")
    else:
        initial = {}
        if request.user.is_authenticated:
            initial = {
                "name": request.user.display_name,
                "email": request.user.email,
            }
        form = FeedbackForm(initial=initial)

    return render(request, "core/feedback.html", {"form": form})


@login_required
def my_feedback(request):
    """Обращения текущего пользователя и ответы администратора."""
    queryset = Feedback.objects.filter(user=request.user).order_by("-created_at")
    paginator = Paginator(queryset, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "core/my_feedback.html",
        {"page_obj": page_obj, "total": paginator.count},
    )


@login_required
@admin_required
def feedback_list(request):
    """Список обращений для администратора с фильтром по статусу."""
    queryset = Feedback.objects.select_related("user").order_by("-created_at")
    status = request.GET.get("status", "")
    if status in Feedback.Status.values:
        queryset = queryset.filter(status=status)

    counts = {
        row["status"]: row["total"]
        for row in Feedback.objects.values("status").annotate(total=Count("id"))
    }
    statuses = [
        (value, label, counts.get(value, 0)) for value, label in Feedback.Status.choices
    ]
    paginator = Paginator(queryset, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "total": paginator.count,
        "all_total": sum(counts.values()),
        "status": status,
        "counts": counts,
        "statuses": statuses,
    }
    return render(request, "core/feedback_list.html", context)


@login_required
@admin_required
def feedback_detail(request, pk: int):
    """Просмотр и обработка обращения: статус, ответ, отметка времени."""
    entry = get_object_or_404(Feedback, pk=pk)

    if request.method == "POST":
        form = FeedbackProcessForm(request.POST, instance=entry)
        if form.is_valid():
            entry = form.save(commit=False)
            if entry.status == Feedback.Status.CLOSED and entry.processed_at is None:
                entry.processed_at = timezone.now()
            entry.save()
            log_action(request, "feedback.process", obj=entry, details={"status": entry.status})
            messages.success(request, "Обращение обновлено.")
            return redirect("core:feedback_list")
        messages.error(request, "Проверьте заполнение полей.")
    else:
        form = FeedbackProcessForm(instance=entry)

    return render(request, "core/feedback_detail.html", {"entry": entry, "form": form})


def health(request):
    """Проверка работоспособности приложения (для мониторинга и смоук-теста)."""
    return JsonResponse({"status": "ok", "timestamp": timezone.now().isoformat()})


@login_required
@admin_required
def admin_dashboard(request):
    """Панель администратора: сводка по системе и последние действия."""
    from accounts.models import User
    from core.models import AuditLog, Feedback
    from documents.models import Document
    from ml.models import MLModel, TrainingRun
    from similarity.models import Comparison

    role_counts = {row["role"]: row["total"] for row in User.objects.values("role").annotate(total=Count("id"))}
    verdict_counts = {
        row["verdict"]: row["total"]
        for row in Comparison.objects.values("verdict").annotate(total=Count("id"))
    }

    context = {
        "users_total": User.objects.count(),
        "role_counts": role_counts,
        "documents_total": Document.objects.count(),
        "corpus_total": Document.objects.filter(is_corpus=True).count(),
        "comparisons_total": Comparison.objects.count(),
        "verdict_counts": verdict_counts,
        "models_total": MLModel.objects.count(),
        "active_model": MLModel.objects.filter(is_active=True).first(),
        "training_total": TrainingRun.objects.count(),
        "feedback_new": Feedback.objects.filter(status=Feedback.Status.NEW).count(),
        "recent_users": User.objects.order_by("-date_joined")[:5],
        "recent_comparisons": Comparison.objects.select_related("owner").order_by("-created_at")[:6],
        "recent_feedback": Feedback.objects.order_by("-created_at")[:5],
        "recent_audit": AuditLog.objects.select_related("user").order_by("-created_at")[:6],
    }
    return render(request, "core/admin_dashboard.html", context)

