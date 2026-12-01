"""Извлечение текста из загруженных файлов.

Поддерживаются TXT, DOCX и PDF. Для PDF без текстового слоя (сканов)
выбрасывается понятная ошибка: распознавание изображений не выполняется.
"""
from __future__ import annotations

import io
from pathlib import Path

from django.core.exceptions import ValidationError
from docx import Document as DocxDocument
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".txt", ".docx", ".pdf"}
MAX_FILE_SIZE = 25 * 1024 * 1024


class ExtractionError(ValidationError):
    """Ошибка чтения файла, пригодная для показа пользователю."""


def decode_text_bytes(data: bytes) -> str:
    """Определить кодировку текстового файла по цепочке популярных кодировок."""
    for encoding in ("utf-8-sig", "cp1251", "koi8-r"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def extract_txt(data: bytes) -> str:
    return decode_text_bytes(data)


def extract_docx(data: bytes) -> str:
    document = DocxDocument(io.BytesIO(data))
    parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    parts.append(cell.text)
    return "\n".join(parts)


def extract_pdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            pages.append(text)
    return "\n".join(pages)


def extract_text(filename: str, data: bytes) -> str:
    """Извлечь текст из файла по расширению."""
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ExtractionError(
            f"Формат «{extension or 'без расширения'}» не поддерживается. "
            "Допустимы TXT, DOCX и PDF."
        )

    try:
        if extension == ".txt":
            text = extract_txt(data)
        elif extension == ".docx":
            text = extract_docx(data)
        else:
            text = extract_pdf(data)
    except ValidationError:
        raise
    except Exception as exc:  # повреждённый или защищённый файл
        raise ExtractionError(
            f"Не удалось прочитать файл «{Path(filename).name}». "
            "Возможно, файл повреждён или защищён паролем."
        ) from exc

    text = text.replace("\x00", "").strip()
    if not text:
        if extension == ".pdf":
            raise ExtractionError(
                "В PDF не найден текстовый слой. Документ, вероятно, является сканом: "
                "распознавание изображений не выполняется. Загрузите текст в DOCX или TXT."
            )
        raise ExtractionError("Документ не содержит текста.")
    return text
