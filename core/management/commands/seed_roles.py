"""Создание демонстрационных пользователей трёх ролей.

Запуск: python main.py seed_roles
Пароль берётся из переменной окружения DEMO_PASSWORD.
"""
import os

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User

DEMO_USERS = [
    {
        "username": "admin",
        "email": "admin@textsim.local",
        "first_name": "Администратор",
        "last_name": "Системы",
        "role": User.Role.ADMIN,
        "position": "Администратор сервиса",
        "is_staff": True,
        "is_superuser": True,
    },
    {
        "username": "analyst",
        "email": "analyst@textsim.local",
        "first_name": "Анна",
        "last_name": "Аналитик",
        "role": User.Role.ANALYST,
        "position": "Аналитик учебного отдела",
    },
    {
        "username": "user",
        "email": "user@textsim.local",
        "first_name": "Иван",
        "last_name": "Преподаватель",
        "role": User.Role.USER,
        "position": "Преподаватель кафедры",
    },
]


class Command(BaseCommand):
    help = "Создаёт демонстрационных пользователей: admin, analyst, user."

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.getenv("DEMO_PASSWORD", "Textsim2026!")
        created_count = 0

        for payload in DEMO_USERS:
            data = dict(payload)
            username = data.pop("username")
            user, created = User.objects.get_or_create(username=username, defaults=data)
            if not created:
                for field, value in data.items():
                    setattr(user, field, value)
            user.set_password(password)
            user.save()
            created_count += int(created)
            state = "создан" if created else "обновлён"
            self.stdout.write(f"  {username:8} — {state}")

        self.stdout.write(self.style.SUCCESS(
            f"Готово: создано {created_count}, всего учётных записей {len(DEMO_USERS)}."
        ))
        self.stdout.write(f"Пароль для всех: {password}")
