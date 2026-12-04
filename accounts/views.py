"""Представления аутентификации и личного кабинета."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from accounts.forms import ProfileForm


@login_required
def profile(request):
    """Личный кабинет: данные профиля, статистика и последние действия."""
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Данные профиля обновлены.")
            return redirect("accounts:profile")
        messages.error(request, "Проверьте заполнение полей.")
    else:
        form = ProfileForm(instance=request.user)

    user = request.user
    from documents.models import Document
    from reports.models import GeneratedReport
    from similarity.models import Comparison

    context = {
        "form": form,
        "documents_count": Document.objects.filter(owner=user).count(),
        "comparisons_count": Comparison.objects.filter(owner=user).count(),
        "reports_count": GeneratedReport.objects.filter(owner=user).count(),
        "recent_documents": Document.objects.filter(owner=user).order_by("-created_at")[:5],
        "recent_comparisons": Comparison.objects.filter(owner=user).order_by("-created_at")[:5],
    }
    return render(request, "accounts/profile.html", context)


def login(request):
    return auth_views.LoginView.as_view(template_name="registration/login.html")(request)


def logout(request):
    return auth_views.LogoutView.as_view()(request)
