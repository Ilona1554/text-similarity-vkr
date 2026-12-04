"""Права доступа к ML-разделу.

Требования программы фиксируют только наличие трёх ролей, поэтому матрица прав
определена проектом: аналитик готовит данные и корпус, обучение и активация
моделей — административная операция (меняет поведение системы для всех).
"""
from __future__ import annotations

from functools import wraps

from django.core.exceptions import PermissionDenied

from accounts.models import User


def _role(user) -> str | None:
    if not getattr(user, "is_authenticated", False):
        return None
    if getattr(user, "is_superuser", False):
        return User.Role.ADMIN
    return getattr(user, "role", None)


def is_admin(user) -> bool:
    return _role(user) == User.Role.ADMIN


def is_analyst(user) -> bool:
    return _role(user) in {User.Role.ADMIN, User.Role.ANALYST}


def can_train_models(user) -> bool:
    """Обучение, активация и загрузка моделей — только администратор."""
    return is_admin(user)


def can_manage_datasets(user) -> bool:
    """Загрузка наборов данных и работа с корпусом — аналитик и администратор."""
    return is_analyst(user)


def can_view_models(user) -> bool:
    """Просмотр моделей и метрик — любой авторизованный пользователь."""
    return bool(getattr(user, "is_authenticated", False))


def admin_required(view):
    """Декоратор: 403, если пользователь не администратор."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not can_train_models(request.user):
            raise PermissionDenied("Раздел доступен только администратору.")
        return view(request, *args, **kwargs)

    return wrapper


def analyst_required(view):
    """Декоратор: 403, если пользователь не аналитик и не администратор."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not can_manage_datasets(request.user):
            raise PermissionDenied("Раздел доступен аналитику и администратору.")
        return view(request, *args, **kwargs)

    return wrapper
