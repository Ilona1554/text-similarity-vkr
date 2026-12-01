"""Модель пользователя с ролевой моделью доступа."""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Пользователь системы. Роль определяет доступные разделы."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Администратор"
        ANALYST = "analyst", "Аналитик"
        USER = "user", "Пользователь"

    role = models.CharField(
        "Роль",
        max_length=16,
        choices=Role.choices,
        default=Role.USER,
        db_index=True,
    )
    organization = models.CharField("Организация / подразделение", max_length=255, blank=True)
    position = models.CharField("Должность", max_length=255, blank=True)

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["-date_joined"]

    def __str__(self) -> str:
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_analyst_role(self) -> bool:
        return self.role in {self.Role.ADMIN, self.Role.ANALYST} or self.is_superuser

    @property
    def display_name(self) -> str:
        return self.get_full_name() or self.username
