"""Права доступа на основе ролей пользователя.

Каноническая реализация: используется в core, ml и других приложениях.
"""
from __future__ import annotations

from functools import wraps

from django.core.exceptions import PermissionDenied

from accounts.models import User


def role_of(user) -> str | None:
    if not getattr(user, "is_authenticated", False):
        return None
    if getattr(user, "is_superuser", False):
        return User.Role.ADMIN
    return getattr(user, "role", None)


def is_admin(user) -> bool:
    return role_of(user) == User.Role.ADMIN


def is_analyst(user) -> bool:
    return role_of(user) in {User.Role.ADMIN, User.Role.ANALYST}


def admin_required(view):
    """403, если пользователь не администратор."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_admin(request.user):
            raise PermissionDenied("Раздел доступен только администратору.")
        return view(request, *args, **kwargs)

    return wrapper


def analyst_required(view):
    """403, если пользователь не аналитик и не администратор."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_analyst(request.user):
            raise PermissionDenied("Раздел доступен аналитику и администратору.")
        return view(request, *args, **kwargs)

    return wrapper
