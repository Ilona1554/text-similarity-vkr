"""Модели документов: карточка документа и его фрагменты."""
from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils import timezone


def document_upload_path(instance: "Document", filename: str) -> str:
    """Путь хранения оригинала: documents/<год>/<месяц>/<день>/<имя>."""
    today = timezone.now()
    return f"documents/{today:%Y/%m/%d}/{Path(filename).name}"


class Document(models.Model):
    """Загруженный документ. Текст хранится в БД, файл — в media."""

    class FileType(models.TextChoices):
        TXT = "txt", "TXT"
        DOCX = "docx", "DOCX"
        PDF = "pdf", "PDF"
        PASTE = "paste", "Вставленный текст"

    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Загружен"
        EXTRACTED = "extracted", "Текст извлечён"
        FAILED = "failed", "Ошибка извлечения"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Владелец",
        on_delete=models.CASCADE,
        related_name="documents",
    )
    title = models.CharField("Название", max_length=255)
    file = models.FileField("Файл", upload_to=document_upload_path, blank=True)
    file_type = models.CharField("Тип файла", max_length=8, choices=FileType.choices, default=FileType.TXT)
    size_bytes = models.PositiveIntegerField("Размер, байт", default=0)

    content = models.TextField("Текст документа", blank=True)
    content_hash = models.CharField("Хеш содержимого", max_length=64, blank=True, db_index=True)

    language = models.CharField("Язык", max_length=8, default="ru")
    char_count = models.PositiveIntegerField("Символов", default=0)
    word_count = models.PositiveIntegerField("Слов", default=0)
    sentence_count = models.PositiveIntegerField("Предложений", default=0)

    status = models.CharField(
        "Статус", max_length=16, choices=Status.choices, default=Status.UPLOADED, db_index=True
    )
    error_message = models.TextField("Сообщение об ошибке", blank=True)

    is_corpus = models.BooleanField(
        "Источник для поиска совпадений",
        default=False,
        db_index=True,
        help_text="Эталонный документ (учебник, статья, прошлая работа), "
        "с которым сравниваются проверяемые тексты.",
    )

    created_at = models.DateTimeField("Создан", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        verbose_name = "Документ"
        verbose_name_plural = "Документы"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["owner", "-created_at"]),
            models.Index(fields=["is_corpus", "status"]),
        ]

    def __str__(self) -> str:
        return self.title

    @property
    def short_content(self) -> str:
        text = " ".join(self.content.split())
        return text[:200] + ("…" if len(text) > 200 else "")

    def refresh_stats(self) -> None:
        """Пересчитать статистику по тексту (символы, слова, предложения)."""
        from similarity.textproc import count_stats

        stats = count_stats(self.content)
        self.char_count = stats["chars"]
        self.word_count = stats["words"]
        self.sentence_count = stats["sentences"]


class DocumentChunk(models.Model):
    """Фрагмент документа (абзац/предложение) для поиска совпадений."""

    document = models.ForeignKey(
        Document, verbose_name="Документ", on_delete=models.CASCADE, related_name="chunks"
    )
    index = models.PositiveIntegerField("Порядковый номер")
    text = models.TextField("Текст фрагмента")
    char_start = models.PositiveIntegerField("Начало, символ", default=0)
    char_end = models.PositiveIntegerField("Конец, символ", default=0)

    class Meta:
        verbose_name = "Фрагмент документа"
        verbose_name_plural = "Фрагменты документов"
        ordering = ["document", "index"]
        constraints = [
            models.UniqueConstraint(fields=["document", "index"], name="uniq_chunk_per_document"),
        ]

    def __str__(self) -> str:
        return f"{self.document.title} #{self.index}"
