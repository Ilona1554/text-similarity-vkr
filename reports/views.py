"""Представления раздела отчётов."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from reports.models import GeneratedReport
from reports.services import BUILDERS, create_report
from similarity.models import Comparison


def _visible_reports(user):
    queryset = GeneratedReport.objects.select_related("owner", "comparison")
    if getattr(user, "is_analyst_role", False):
        return queryset
    return queryset.filter(owner=user)


def _can_access_comparison(user, comparison: Comparison) -> bool:
    return comparison.owner_id == user.pk or getattr(user, "is_analyst_role", False)


@login_required
def report_list(request):
    """Список сформированных отчётов."""
    queryset = _visible_reports(request.user)
    paginator = Paginator(queryset, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "reports/list.html",
        {"page_obj": page_obj, "total": paginator.count},
    )


@login_required
@require_POST
def report_create(request, pk: int):
    """Сформировать отчёт по результату проверки."""
    comparison = get_object_or_404(Comparison, pk=pk)
    if not _can_access_comparison(request.user, comparison):
        raise PermissionDenied("Нет доступа к результату проверки.")

    fmt = request.POST.get("format", "docx")
    try:
        report = create_report(comparison=comparison, fmt=fmt, owner=request.user)
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("similarity:result", pk=comparison.pk)

    messages.success(request, f"Отчёт сформирован: {report.title} ({fmt.upper()}).")
    from core.audit import log_action

    log_action(request, "report.create", obj=report, details={"format": fmt})
    return redirect("reports:list")


@login_required
def report_download(request, pk: int):
    """Скачать файл отчёта."""
    report = get_object_or_404(_visible_reports(request.user), pk=pk)
    if not report.file:
        messages.error(request, "Файл отчёта отсутствует.")
        return redirect("reports:list")

    # На бесплатном хостинге диск временный: после перезапуска файла может не быть.
    # Тогда отчёт формируется заново из сохранённого результата проверки.
    try:
        exists = report.file.storage.exists(report.file.name)
    except (NotImplementedError, OSError):
        exists = True

    if not exists:
        payload = BUILDERS[report.format](report.comparison)
        report.file.save(
            f"report_{report.comparison_id}_{timezone.now():%Y%m%d_%H%M%S}.{report.format}",
            ContentFile(payload),
            save=True,
        )

    return FileResponse(
        report.file.open("rb"),
        as_attachment=True,
        filename=f"{report.title[:80]}.{report.format}",
    )
