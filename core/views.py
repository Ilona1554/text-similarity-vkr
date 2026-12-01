"""Представления служебных разделов: главная, справка, обратная связь, health."""
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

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


STUB_TITLES = {
    "documents:list": "Корпус документов",
    "documents:upload": "Загрузка документа",
    "documents:detail": "Карточка документа",
    "similarity:compare": "Проверка пары текстов",
    "similarity:search": "Поиск похожих документов в корпусе",
    "similarity:history": "История проверок",
    "ml:dataset_upload": "Данные для обучения",
    "ml:train": "Обучение модели",
    "ml:model_list": "Модели",
    "ml:metrics": "Метрики качества",
    "reports:list": "Отчёты",
    "accounts:profile": "Личный кабинет",
    "core:admin_dashboard": "Панель администратора",
}

STUB_STAGE = {
    "documents": 5,
    "similarity": 5,
    "ml": 4,
    "reports": 5,
    "accounts:profile": 5,
    "core:admin_dashboard": 5,
}


def stub(request):
    """Временная страница для разделов в разработке (этапы 4–6)."""
    match = request.resolver_match
    key = f"{match.namespace}:{match.url_name}" if match.namespace else match.url_name
    title = STUB_TITLES.get(key, "Раздел в разработке")
    stage = STUB_STAGE.get(match.namespace, 6)
    return render(request, "core/stub.html", {"title": title, "stage": stage})

