"""Тесты извлечения текста из файлов TXT, DOCX и PDF."""
from __future__ import annotations

import io

import pytest
from docx import Document as DocxDocument

from documents.services.extraction import ExtractionError, extract_text


def build_pdf(text: str = "Hello TextSim") -> bytes:
    """Собрать минимальный корректный PDF с одной строкой текста."""
    content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET" if text else ""
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        "/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = "%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n"
    xref_position = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n"
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_position}\n%%EOF\n"
    )
    return out.encode("latin-1")


def build_docx() -> bytes:
    """Собрать DOCX с абзацами и таблицей."""
    document = DocxDocument()
    document.add_paragraph("Первый абзац документа.")
    document.add_paragraph("Второй абзац содержит текст для проверки.")
    table = document.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Ячейка таблицы"
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_extract_txt_utf8():
    data = "Проверка извлечения текста.".encode("utf-8")
    assert extract_text("doc.txt", data) == "Проверка извлечения текста."


def test_extract_txt_cp1251():
    data = "Текст в кодировке Windows-1251.".encode("cp1251")
    assert "Windows-1251" in extract_text("doc.txt", data)


def test_extract_docx_includes_paragraphs_and_tables():
    text = extract_text("doc.docx", build_docx())
    assert "Первый абзац документа." in text
    assert "Второй абзац содержит текст" in text
    assert "Ячейка таблицы" in text


def test_extract_pdf_with_text_layer():
    assert extract_text("doc.pdf", build_pdf()) == "Hello TextSim"


def test_extract_pdf_without_text_layer_raises():
    with pytest.raises(ExtractionError) as error:
        extract_text("scan.pdf", build_pdf(text=""))
    assert "текстовый слой" in str(error.value)


def test_extract_rejects_unsupported_extension():
    with pytest.raises(ExtractionError) as error:
        extract_text("doc.rtf", b"some text")
    assert "не поддерживается" in str(error.value)


def test_extract_corrupted_docx_raises():
    with pytest.raises(ExtractionError) as error:
        extract_text("broken.docx", b"not a real docx")
    assert "Не удалось прочитать" in str(error.value)


def test_extract_rejects_empty_text_file():
    with pytest.raises(ExtractionError):
        extract_text("empty.txt", b"   \n\t  ")
