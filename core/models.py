"""Служебные модели: обратная связь и журнал действий."""
from django.conf import settings
from django.db import models


class Feedback(models.Model):
    """Сообщение из формы обратной связи."""

    class Status(models.TextChoices):
        NEW = "new", "Новое"
        IN_PROGRESS = "in_progress", "В работе"
        CLOSED = "closed", "Закрыто"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Пользователь",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="feedback_messages",
    )
    name = models.CharField("Имя", max_length=150)
    email = models.EmailField("E-mail")
    subject = models.CharField("Тема", max_length=255)
    message = models.TextField("Сообщение")
    status = models.CharField(
        "Статус", max_length=16, choices=Status.choices, default=Status.NEW, db_index=True
    )
    response = models.TextField("Ответ", blank=True)
    created_at = models.DateTimeField("Создано", auto_now_add=True, db_index=True)
    processed_at = models.DateTimeField("Обработано", null=True, blank=True)

    class Meta:
        verbose_name = "Обращение"
        verbose_name_plural = "Обращения"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.subject} — {self.name}"


class AuditLog(models.Model):
    """Журнал значимых действий пользователей."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Пользователь",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_entries",
    )
    action = models.CharField("Действие", max_length=64, db_index=True)
    object_type = models.CharField("Тип объекта", max_length=64, blank=True)
    object_id = models.CharField("Идентификатор объекта", max_length=64, blank=True)
    details = models.JSONField("Подробности", default=dict, blank=True)
    ip_address = models.GenericIPAddressField("IP-адрес", null=True, blank=True)
    created_at = models.DateTimeField("Создано", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Запись журнала"
        verbose_name_plural = "Журнал действий"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["action", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.created_at:%d.%m.%Y %H:%M} {self.action}"
