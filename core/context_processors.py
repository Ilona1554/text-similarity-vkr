"""Контекст-процессор: пункты меню и служебная информация для шаблонов."""
from __future__ import annotations

from django.conf import settings

from core.navigation import NAV_ITEMS


def navigation(request) -> dict:
    user = getattr(request, "user", None)
    is_authenticated = bool(user and user.is_authenticated)
    is_admin = bool(is_authenticated and getattr(user, "is_admin_role", False))

    items = []
    for item in NAV_ITEMS:
        if item.get("admin_only") and not is_admin:
            continue
        items.append(item)

    return {
        "nav_items": items,
        "app_name": "TextSim",
        "app_version": "0.1.0",
        "debug_mode": settings.DEBUG,
    }
