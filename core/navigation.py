"""Навигация приложения: единый список пунктов меню."""
from __future__ import annotations

NAV_ITEMS: list[dict] = [
    {"label": "Главная", "url_name": "core:home", "icon": "house", "enabled": True},
    {"label": "Проверка пары", "url_name": "similarity:compare", "icon": "shuffle", "enabled": True},
    {"label": "Поиск по источникам", "url_name": "similarity:search", "icon": "search", "enabled": True},
    {"label": "Документы", "url_name": "documents:list", "icon": "folder2-open", "enabled": True},
    {
        "label": "Данные для обучения",
        "url_name": "ml:dataset_list",
        "icon": "database-add",
        "enabled": True,
        "min_role": "analyst",
    },
    {
        "label": "Обучение модели",
        "url_name": "ml:train",
        "icon": "cpu",
        "enabled": True,
        "min_role": "admin",
    },
    {"label": "Модели", "url_name": "ml:model_list", "icon": "boxes", "enabled": True},
    {"label": "Метрики качества", "url_name": "ml:metrics", "icon": "graph-up", "enabled": True},
    {
        "label": "История проверок",
        "url_name": "similarity:history",
        "icon": "clock-history",
        "enabled": True,
    },
    {"label": "Отчёты проверок", "url_name": "reports:list", "icon": "file-earmark-text", "enabled": True},
    {"label": "Личный кабинет", "url_name": "accounts:profile", "icon": "person-circle", "enabled": True},
    {
        "label": "Администрирование",
        "url_name": "core:admin_dashboard",
        "icon": "shield-lock",
        "enabled": True,
        "min_role": "admin",
    },
    {"label": "Справка", "url_name": "core:help", "icon": "question-circle", "enabled": True},
    {"label": "Обратная связь", "url_name": "core:feedback", "icon": "envelope", "enabled": True},
    {"label": "Мои обращения", "url_name": "core:my_feedback", "icon": "envelope-open", "enabled": True},
]
