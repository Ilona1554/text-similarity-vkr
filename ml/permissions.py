"""Права доступа к ML-разделу.

Требования программы фиксируют только наличие трёх ролей, поэтому матрица прав
определена проектом: аналитик готовит данные и корпус, обучение и активация
моделей — административная операция (меняет поведение системы для всех).
"""
from __future__ import annotations

from accounts.permissions import (
    admin_required,
    analyst_required,
    is_admin,
    is_analyst,
    role_of,
)


def can_train_models(user) -> bool:
    """Обучение, активация и загрузка моделей — только администратор."""
    return is_admin(user)


def can_manage_datasets(user) -> bool:
    """Загрузка наборов данных и работа с корпусом — аналитик и администратор."""
    return is_analyst(user)


def can_view_models(user) -> bool:
    """Просмотр моделей и метрик — любой авторизованный пользователь."""
    return bool(getattr(user, "is_authenticated", False))


__all__ = [
    "admin_required",
    "analyst_required",
    "can_manage_datasets",
    "can_train_models",
    "can_view_models",
    "is_admin",
    "is_analyst",
    "role_of",
]
