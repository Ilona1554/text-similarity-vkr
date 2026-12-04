"""Фабрики тестовых данных: документы, PDF, DOCX, тексты."""
from __future__ import annotations

import io

from docx import Document as DocxDocument

TEXT_SIMILAR = (
    "Проверка текстовых документов на заимствования включает сравнение пар текстов. "
    "Система рассчитывает метрики схожести и находит совпадающие фрагменты. "
    "Результаты сохраняются в истории проверок и выгружаются в отчёт. "
) * 2

TEXT_OTHER = (
    "Бухгалтерский учёт операций включает проводки по счетам и расчёт баланса. "
    "Финансовая отчётность формируется по итогам квартала. "
) * 2


def build_pdf(text: str = "Hello TextSim") -> bytes:
    """Минимальный корректный PDF с одной строкой текста."""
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
    """DOCX с абзацами и таблицей."""
    document = DocxDocument()
    document.add_paragraph("Первый абзац документа.")
    document.add_paragraph("Второй абзац содержит текст для проверки.")
    table = document.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Ячейка таблицы"
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def csv_dataset(rows: int = 40) -> bytes:
    """CSV-набор пар текстов в требуемом формате."""
    lines = ["text1,text2,label"]
    for index in range(rows):
        if index % 2:
            lines.append(
                f"проверка текстов документ {index},"
                f"проверка текстов документ {index} пересказ,1"
            )
        else:
            lines.append(f"погода море пляж {index},бухгалтерский учет проводки {index},0")
    return "\n".join(lines).encode("utf-8")
