"""Запись действий пользователей в журнал.

Журнал используется на панели администратора и в технической админке.
"""
from __future__ import annotations

from typing import Any

from core.models import AuditLog


def client_ip(request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_action(
    request,
    action: str,
    *,
    obj: Any | None = None,
    details: dict | None = None,
) -> AuditLog:
    """Сохранить запись журнала. Ошибки записи не должны ломать основной сценарий."""
    user = getattr(request, "user", None)
    entry = AuditLog(
        user=user if getattr(user, "is_authenticated", False) else None,
        action=action,
        object_type=obj.__class__.__name__ if obj is not None else "",
        object_id=str(getattr(obj, "pk", "")) if obj is not None else "",
        details=details or {},
        ip_address=client_ip(request),
    )
    entry.save()
    return entry
