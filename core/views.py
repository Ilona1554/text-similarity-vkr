"""Представления служебных разделов: главная, справка, обратная связь, health, админ-панель."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.permissions import admin_required
from core.forms import FeedbackForm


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

