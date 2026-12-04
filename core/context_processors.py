"""Контекст-процессор: пункты меню и служебная информация для шаблонов."""
from __future__ import annotations

from django.conf import settings

from core.navigation import NAV_ITEMS

ROLE_LEVEL = {"user": 0, "analyst": 1, "admin": 2}


def _role_level(user) -> int:
    if not getattr(user, "is_authenticated", False):
        return -1
    if getattr(user, "is_superuser", False):
        return ROLE_LEVEL["admin"]
    return ROLE_LEVEL.get(getattr(user, "role", ""), 0)


def navigation(request) -> dict:
    user = getattr(request, "user", None)
    level = _role_level(user)
    is_admin = level >= ROLE_LEVEL["admin"]

    items = []
    for item in NAV_ITEMS:
        min_role = item.get("min_role")
        if min_role and level < ROLE_LEVEL[min_role]:
            continue
        if item.get("admin_only") and not is_admin:
            continue
        items.append(item)

    return {
        "nav_items": items,
        "app_name": "TextSim",
        "app_version": "0.1.0",
        "debug_mode": settings.DEBUG,
        "is_admin_role": is_admin,
    }
