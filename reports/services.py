"""Формирование отчётов DOCX и XLSX по результатам сравнения."""
from __future__ import annotations

from io import BytesIO

from django.core.files.base import ContentFile
from django.utils import timezone
from docx import Document as DocxDocument
from docx.shared import Cm, Pt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from reports.models import GeneratedReport

METRIC_LABELS = {
    "cosine_word": "Косинус TF-IDF (слова)",
    "cosine_char": "Косинус TF-IDF (символы)",
    "cosine": "Итоговый косинус TF-IDF",
    "jaccard": "Jaccard по шинглам",
    "dice": "Dice по шинглам",
    "containment": "Вложенность (containment)",
    "token_overlap": "Пересечение токенов",
    "levenshtein": "Левенштейн (нормированный)",
    "sequence": "SequenceMatcher",
}

VERDICT_LABELS = {
    "duplicate": "Полное совпадение",
    "paraphrase": "Пересказ / высокая близость",
    "related": "Тематическая близость",
    "different": "Разные тексты",
    "unknown": "Не определено",
}


def _summary_rows(comparison) -> list[tuple[str, str]]:
    scores = comparison.scores or {}
    rows = [
        ("Дата проверки", comparison.created_at.strftime("%d.%m.%Y %H:%M")),
        ("Первый текст", comparison.left_title or "Текст 1"),
        ("Второй текст", comparison.right_title or "Текст 2"),
        ("Вердикт", VERDICT_LABELS.get(comparison.verdict, comparison.verdict)),
        ("Итоговый косинус", str(scores.get("cosine", "—"))),
        ("Вложенность", str(scores.get("containment", "—"))),
        ("Совпавших фрагментов", str(comparison.fragments.count())),
        ("Время обработки, мс", str(comparison.duration_ms)),
    ]
    if comparison.probability is not None:
        rows.append(("Вероятность модели", f"{comparison.probability:.3f}"))
    if comparison.model_used:
        rows.append(
            ("Модель", f"{comparison.model_used.name} v{comparison.model_used.version}")
        )
    return rows


def build_docx(comparison) -> bytes:
    """Отчёт DOCX: сводка, метрики и совпавшие фрагменты."""
    document = DocxDocument()

    style = document.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)

    document.add_heading("Отчёт о проверке схожести текстов", level=1)
    document.add_paragraph(
        "Отчёт сформирован автоматически сервисом TextSim по результатам проверки "
        "текстовых документов на заимствования и смысловую близость."
    )

    document.add_heading("Сводка", level=2)
    summary = document.add_table(rows=0, cols=2)
    summary.style = "Table Grid"
    for name, value in _summary_rows(comparison):
        cells = summary.add_row().cells
        cells[0].text = name
        cells[1].text = value

    document.add_heading("Метрики схожести", level=2)
    metrics = document.add_table(rows=1, cols=2)
    metrics.style = "Table Grid"
    metrics.rows[0].cells[0].text = "Метрика"
    metrics.rows[0].cells[1].text = "Значение"
    for key, label in METRIC_LABELS.items():
        row = metrics.add_row().cells
        row[0].text = label
        row[1].text = str((comparison.scores or {}).get(key, "—"))

    fragments = comparison.fragments.all()
    document.add_heading("Совпавшие фрагменты", level=2)
    if fragments:
        table = document.add_table(rows=1, cols=4)
        table.style = "Table Grid"
        headers = ("№", "Позиции (текст 1 / текст 2)", "Схожесть", "Фрагмент")
        for index, header in enumerate(headers):
            table.rows[0].cells[index].text = header

        for number, fragment in enumerate(fragments, start=1):
            row = table.add_row().cells
            row[0].text = str(number)
            row[1].text = (
                f"{fragment.left_start}–{fragment.left_end} / "
                f"{fragment.right_start}–{fragment.right_end}"
            )
            row[2].text = f"{fragment.similarity:.2f}"
            row[3].text = fragment.text[:400]
    else:
        document.add_paragraph("Совпавшие фрагменты не обнаружены.")

    document.add_paragraph()
    document.add_paragraph(
        f"Отчёт сформирован {timezone.localtime():%d.%m.%Y %H:%M}. "
        "Результат носит рекомендательный характер: окончательное решение принимает эксперт."
    )

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def build_xlsx(comparison) -> bytes:
    """Отчёт XLSX: листы «Сводка», «Метрики», «Фрагменты»."""
    workbook = Workbook()
    header_font = Font(bold=True)
    header_fill = PatternFill("solid", fgColor="DDEBF7")

    summary = workbook.active
    summary.title = "Сводка"
    summary.append(["Показатель", "Значение"])
    for cell in summary[1]:
        cell.font = header_font
        cell.fill = header_fill
    for name, value in _summary_rows(comparison):
        summary.append([name, value])
    summary.column_dimensions["A"].width = 32
    summary.column_dimensions["B"].width = 52

    metrics = workbook.create_sheet("Метрики")
    metrics.append(["Метрика", "Значение"])
    for cell in metrics[1]:
        cell.font = header_font
        cell.fill = header_fill
    for key, label in METRIC_LABELS.items():
        metrics.append([label, (comparison.scores or {}).get(key)])
    metrics.column_dimensions["A"].width = 34
    metrics.column_dimensions["B"].width = 14

    fragments_sheet = workbook.create_sheet("Фрагменты")
    fragments_sheet.append(
        ["№", "Начало (текст 1)", "Конец (текст 1)", "Начало (текст 2)", "Конец (текст 2)", "Схожесть", "Фрагмент"]
    )
    for cell in fragments_sheet[1]:
        cell.font = header_font
        cell.fill = header_fill

    for number, fragment in enumerate(comparison.fragments.all(), start=1):
        fragments_sheet.append(
            [
                number,
                fragment.left_start,
                fragment.left_end,
                fragment.right_start,
                fragment.right_end,
                fragment.similarity,
                fragment.text[:500],
            ]
        )
    for column, width in zip("ABCDEFG", (5, 18, 18, 18, 18, 12, 80)):
        fragments_sheet.column_dimensions[column].width = width

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


BUILDERS = {"docx": build_docx, "xlsx": build_xlsx}
CONTENT_TYPES = {
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def create_report(*, comparison, fmt: str, owner) -> GeneratedReport:
    """Сформировать файл отчёта и сохранить запись в БД."""
    if fmt not in BUILDERS:
        raise ValueError(f"Неподдерживаемый формат отчёта: {fmt}")

    payload = BUILDERS[fmt](comparison)
    title = f"Отчёт — {comparison.left_title or 'Текст 1'} ↔ {comparison.right_title or 'Текст 2'}"
    report = GeneratedReport(
        owner=owner,
        comparison=comparison,
        title=title[:255],
        format=fmt,
    )
    report.file.save(
        f"report_{comparison.pk}_{timezone.now():%Y%m%d_%H%M%S}.{fmt}",
        ContentFile(payload),
        save=False,
    )
    report.save()
    return report
