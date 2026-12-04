"""Сигналы приложения: журналирование входа пользователя."""
from __future__ import annotations

from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from core.models import AuditLog


@receiver(user_logged_in)
def log_login(sender, request, user, **kwargs):
    """Записать факт входа в журнал действий."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "") if request else ""
    ip_address = forwarded.split(",")[0].strip() if forwarded else (request.META.get("REMOTE_ADDR") if request else None)
    AuditLog.objects.create(
        user=user,
        action="auth.login",
        object_type="User",
        object_id=str(user.pk),
        details={"username": user.username},
        ip_address=ip_address,
    )
