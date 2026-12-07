"""Сборка отчёта по преддипломной практике в DOCX.

Запуск: python scripts/build_report.py
Вход: docs/report/content/*.md, docs/report/diagrams, docs/report/assets,
      docs/screens, docs/figures, титульный лист docs/report/title.png.
Выход: ../Иванова_ПД_Отчет.docx
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import latex2mathml.converter
import mathml2omml
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = PROJECT_ROOT / "docs" / "report" / "content"
TITLE_IMAGE = PROJECT_ROOT / "docs" / "report" / "title.png"
OUTPUT = PROJECT_ROOT.parent / "Иванова_ПД_Отчет.docx"

FONT = "Times New Roman"
MONO = "Consolas"
MATH_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"

figure_no = 0
table_no = 0
listing_no = 0
in_bibliography = False
OUT = None
in_landscape = False


# --- низкоуровневые помощники ------------------------------------------------


def set_run_font(run, name: str = FONT, size: float = 14, bold: bool | None = None, italic: bool = False) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.font.italic = italic
    if bold is not None:
        run.font.bold = bold
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    rfonts.set(qn("w:eastAsia"), name)


def append_inline_math(paragraph, latex: str, size: float = 14) -> None:
    try:
        mathml = latex2mathml.converter.convert(latex)
        omml = mathml2omml.convert(mathml)
        if "<m:oMath>" in omml:
            omml = omml.replace("<m:oMath>", f'<m:oMath xmlns:m="{MATH_NS}">', 1)
        elif "<m:oMathPara>" in omml:
            omml = omml.replace("<m:oMathPara>", f'<m:oMathPara xmlns:m="{MATH_NS}">', 1)
        paragraph._p.append(parse_xml(omml))
    except Exception:
        run = paragraph.add_run(latex)
        set_run_font(run, size=size, italic=True)


def add_inline(paragraph, text: str, size: float = 14, bold: bool = False) -> None:
    tokens = re.split(r"(\*\*.+?\*\*|`[^`]+`|\$[^$]+\$)", text)
    for token in tokens:
        if not token:
            continue
        if token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2].replace("$", ""))
            set_run_font(run, size=size, bold=True)
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, name=MONO, size=max(size - 2, 9), bold=False)
        elif token.startswith("$") and token.endswith("$") and len(token) > 2:
            append_inline_math(paragraph, token[1:-1], size=size)
        else:
            run = paragraph.add_run(token.replace("$", ""))
            set_run_font(run, size=size, bold=bold)


def field(paragraph, instruction: str, placeholder: str = "") -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    run._r.append(begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    run._r.append(instr)

    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    run._r.append(separate)

    text = paragraph.add_run(placeholder)
    set_run_font(text)

    end_run = paragraph.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    end_run._r.append(end)


def add_page_number_footer(section) -> None:
    footer = section.footer
    footer.is_linked_to_previous = False
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paragraph.paragraph_format.first_line_indent = Cm(0)
    field(paragraph, "PAGE", "2")
    for run in paragraph.runs:
        set_run_font(run, size=12)


def set_cell_shading(cell, color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tc_pr.append(shd)


def set_table_borders(table, color: str = "64748B", size: str = "6") -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)
        borders.append(element)
    tbl_pr.append(borders)


def style_table(table, font_size: float = 11) -> None:
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row_index, row in enumerate(table.rows):
        tr_pr = row._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)
        if row_index == 0:
            header = OxmlElement("w:tblHeader")
            tr_pr.append(header)
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.first_line_indent = Cm(0)
                paragraph.paragraph_format.line_spacing = 1.0
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for run in paragraph.runs:
                    set_run_font(run, size=font_size, bold=(row_index == 0))
            if row_index == 0:
                set_cell_shading(cell, "E2E8F0")
    # ширина по странице
    for row in table.rows:
        for cell in row.cells:
            cell.width = Cm(16.2 / max(len(row.cells), 1))


def add_caption(text: str, kind: str, number: int, align=WD_ALIGN_PARAGRAPH.CENTER) -> None:
    paragraph = OUT.add_paragraph()
    paragraph.alignment = align
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(6)
    run = paragraph.add_run(f"{kind} {number} — {text}")
    set_run_font(run, size=12)


def add_math(latex: str) -> None:
    paragraph = OUT.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(6)
    try:
        mathml = latex2mathml.converter.convert(latex)
        omml = mathml2omml.convert(mathml)
        if "<m:oMath>" in omml:
            omml = omml.replace("<m:oMath>", f'<m:oMath xmlns:m="{MATH_NS}">', 1)
        elif "<m:oMathPara>" in omml:
            omml = omml.replace("<m:oMathPara>", f'<m:oMathPara xmlns:m="{MATH_NS}">', 1)
        paragraph._p.append(parse_xml(omml))
    except Exception:
        run = paragraph.add_run(latex)
        set_run_font(run, size=14, italic=True)


def start_landscape() -> None:
    global in_landscape
    section = OUT.add_section(WD_SECTION.NEW_PAGE)
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Cm(29.7)
    section.page_height = Cm(21)
    section.left_margin = Cm(2)
    section.right_margin = Cm(2)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    in_landscape = True


def end_landscape() -> None:
    global in_landscape
    section = OUT.add_section(WD_SECTION.NEW_PAGE)
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3)
    section.right_margin = Cm(1.5)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    in_landscape = False


def add_picture_run(paragraph, png_path: Path, width_cm: float):
    """Вставляет PNG с fallback и, если есть SVG, добавляет векторный слой Word."""
    run = paragraph.add_run()
    shape = run.add_picture(str(png_path), width=Cm(width_cm))

    svg_path = png_path.with_suffix(".svg")
    if not svg_path.exists():
        return shape

    try:
        package = OUT.part.package
        index = len([p for p in package.iter_parts() if str(p.partname).startswith("/word/media/image")]) + 1
        partname = PackURI(f"/word/media/image{index}_vector.svg")
        part = Part(partname, "image/svg+xml", svg_path.read_bytes(), package)
        rel_id = OUT.part.relate_to(part, RT.IMAGE)

        blip = shape._inline.graphic.graphicData.pic.blipFill.blip
        ext_lst = parse_xml(
            '<a:extLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}">'
            f'<asvg:svgBlip r:embed="{rel_id}"/>'
            "</a:ext></a:extLst>"
        )
        blip.append(ext_lst)
    except Exception:
        # векторный слой не критичен: остаётся PNG-версия
        pass
    return shape


def add_picture(path: Path, caption: str) -> None:
    global figure_no, in_landscape
    if not path.exists():
        paragraph = OUT.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(f"[нет файла: {path}]")
        set_run_font(run, size=12)
        return

    with Image.open(path) as image:
        width_px, height_px = image.size
    ratio = height_px / width_px

    figure_no += 1
    width = 16.2
    if ratio > 1.15:
        width = 14.0
    if width * ratio > 21.0:
        width = 21.0 / ratio

    paragraph = OUT.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    add_picture_run(paragraph, path, width)
    add_caption(caption, "Рисунок", figure_no)


def add_table(caption: str, rows: list[list[str]], widths: list[float] | None = None, font_size: float = 10.5) -> None:
    global table_no
    table_no += 1
    add_caption(caption, "Таблица", table_no, align=WD_ALIGN_PARAGRAPH.LEFT)

    columns = max(len(row) for row in rows)
    table = OUT.add_table(rows=len(rows), cols=columns)
    table.style = "Table Grid"
    table.autofit = False
    set_table_borders(table)
    tbl_pr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    width = OxmlElement("w:tblW")
    width.set(qn("w:w"), "5000")
    width.set(qn("w:type"), "pct")
    tbl_pr.append(width)
    for row_index, row in enumerate(rows):
        for col_index in range(columns):
            value = row[col_index] if col_index < len(row) else ""
            cell = table.cell(row_index, col_index)
            cell.text = ""
            paragraph = cell.paragraphs[0]
            add_inline(paragraph, value, size=font_size, bold=(row_index == 0))
    style_table(table, font_size=font_size)
    if widths:
        for row in table.rows:
            for col_index, cell in enumerate(row.cells):
                if col_index < len(widths):
                    cell.width = Cm(widths[col_index])
    OUT.add_paragraph().paragraph_format.space_after = Pt(0)


def add_code(caption: str, code: str) -> None:
    global listing_no
    listing_no += 1
    add_caption(caption, "Листинг", listing_no, align=WD_ALIGN_PARAGRAPH.LEFT)

    table = OUT.add_table(rows=1, cols=1)
    set_table_borders(table, color="94A3B8", size="8")
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F8FAFC")
    cell.text = ""
    first = True
    for line in code.rstrip("\n").splitlines():
        paragraph = cell.paragraphs[0] if first else cell.add_paragraph()
        first = False
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(line if line else " ")
        set_run_font(run, name=MONO, size=9)
    style_table(table, font_size=9)
    OUT.add_paragraph().paragraph_format.space_after = Pt(0)


# --- приложения ---

MOCKUPS = [
    ("Главная", "01_home.svg"),
    ("Вход", "02_login.svg"),
    ("Личный кабинет", "03_profile.svg"),
    ("Документы", "04_documents_list.svg"),
    ("Загрузка документа", "05_document_upload.svg"),
    ("Карточка документа", "06_document_detail.svg"),
    ("Проверка пары текстов", "07_compare.svg"),
    ("Результат проверки", "08_result.svg"),
    ("Поиск по источникам", "09_search.svg"),
    ("История проверок", "10_history.svg"),
    ("Данные для обучения", "11_ml_datasets.svg"),
    ("Обучение модели", "12_ml_train.svg"),
    ("Модели", "13_ml_models.svg"),
    ("Метрики качества", "14_ml_metrics.svg"),
    ("Отчёты", "15_reports.svg"),
    ("Администрирование", "16_admin_dashboard.svg"),
    ("Справка", "17_help.svg"),
    ("Обратная связь", "18_feedback.svg"),
    ("Обращения (админ)", "19_feedback_list.svg"),
    ("Карточка обращения", "20_feedback_detail.svg"),
    ("Мои обращения", "21_my_feedback.svg"),
    ("Загрузка набора данных", "22_dataset_upload.svg"),
    ("Загрузка модели", "23_model_upload.svg"),
]


def add_mockup_table() -> None:
    rows = [["№", "Страница", "Файл макета"]]
    for index, (title, filename) in enumerate(MOCKUPS, 1):
        rows.append([str(index), title, filename])
    add_table("Перечень векторных макетов", rows, widths=[1.2, 9.0, 6.0])


def count_lines(extensions: set[str]) -> tuple[int, list[tuple[str, int]]]:
    skip = {".venv", "venv", "__pycache__", "migrations", "staticfiles", "media", ".git", ".pytest_cache"}
    rows = []
    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in extensions:
            continue
        if any(part in skip for part in path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        lines = sum(
            1
            for line in text.splitlines()
            if line.strip() and not line.strip().startswith(("#", "//"))
        )
        if lines:
            rows.append((str(path.relative_to(PROJECT_ROOT)), lines))
    rows.sort(key=lambda item: item[1], reverse=True)
    return sum(value for _, value in rows), rows


def add_loc_table() -> None:
    py_total, py_rows = count_lines({".py"})
    markup_total, markup_rows = count_lines({".html", ".css", ".js"})

    rows = [["Файл", "Логических строк"]]
    for name, value in py_rows[:18]:
        rows.append([name, str(value)])
    rows.append(["…", "…"])
    rows.append(["Итого Python", str(py_total)])
    rows.append(["Итого разметка и клиентские скрипты", str(markup_total)])
    rows.append(["Всего", str(py_total + markup_total)])
    add_table("Подсчёт логических строк кода", rows, widths=[12.2, 4.0])

    paragraph = OUT.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(1.5)
    add_inline(
        paragraph,
        f"Требование к программному обеспечению — не менее 2 000 логических строк Python. "
        f"Фактически реализовано {py_total} строк Python; с учётом шаблонов, стилей и клиентских "
        f"скриптов — {py_total + markup_total} строк. Подсчёт выполняется скриптом "
        f"`scripts/count_loc.py`; пустые строки и комментарии не учитываются.",
    )


def add_gitlog() -> None:
    output = subprocess.check_output(
        ["git", "log", "--date=short", "--pretty=format:%h|%ad|%s"],
        cwd=PROJECT_ROOT,
        text=True,
        encoding="utf-8",
    )
    lines = [line for line in output.splitlines() if line.strip()]
    rows = [["№", "Коммит", "Дата", "Сообщение"]]
    for index, line in enumerate(lines, 1):
        parts = line.split("|", 2)
        if len(parts) != 3:
            continue
        rows.append([str(index), parts[0], parts[1], parts[2]])
    add_table(f"История коммитов (всего {len(lines)})", rows, widths=[0.9, 1.8, 2.7, 10.8], font_size=8.5)
    paragraph = OUT.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(1.5)
    add_inline(
        paragraph,
        f"История содержит {len(lines)} коммитов; изменения распределены по этапам разработки. "
        "Полная история доступна командой `git log --oneline` в репозитории.",
    )


CHECKLIST = [
    ("Python + Django", "Django 5.1, Python 3.12"),
    ("Бесплатный хостинг, ссылка работает", "Render free tier, https://textsim-i4qg.onrender.com"),
    ("Не CMS, не готовые плагины", "собственный код приложений"),
    ("Не менее 10 страниц", "21 страница интерфейса"),
    ("Макет каждой страницы", "23 SVG-макета"),
    ("Не менее 10 пунктов меню", "15 пунктов"),
    ("Хлебные крошки", "на всех внутренних страницах"),
    ("Форма обратной связи с сохранением в БД", "приложение core, таблица core_feedback"),
    ("Не менее 3 ролей и учётные данные", "user, analyst, admin"),
    ("Панель администратора", "раздел /admin-panel/"),
    ("Личный кабинет", "раздел /accounts/profile/"),
    ("Справка по системе", "раздел /help/"),
    ("PostgreSQL, не MS Access", "PostgreSQL 16, 12 таблиц"),
    ("Корректно в четырёх браузерах", "Chromium, Firefox, Edge, Яндекс.Браузер"),
    ("Корректно на ПК, ноутбуке, смартфоне", "168 снимков, 3 разрешения"),
    ("Нет пустых страниц", "демо-данные и осмысленные тексты"),
    ("Готовность к внедрению", "сценарий, API, план интеграции"),
    ("Документация по развёртыванию", "docs/Установка_и_развёртывание.md"),
    ("Загрузка данных из файлов и внешнего источника", "CSV и встроенные корпуса"),
    ("Обучение модели из интерфейса", "раздел /ml/train/"),
    ("Сохранение модели в файл", "model1.pkl, model2.pkl"),
    ("Загрузка модели из файла", "раздел /ml/models/upload/"),
    ("Применение модели", "проверка пары и поиск"),
    ("Оценка и сохранение результатов", "метрики, TrainingRun, Metric"),
    ("Accuracy не ниже 70 %", "0,7089 и 0,7698"),
    ("Математическое описание", "формулы 1–7"),
    ("Очистка, нормализация, split", "описано в 2.5"),
    ("Визуализация результатов", "ROC, матрица ошибок, важность признаков"),
    ("Итерация улучшения", "v1 → v2, прирост Accuracy 6,09 п.п."),
    ("Четыре метода тестирования", "позитивное, негативное, смоук, UI"),
    ("Тест-план, кейсы, баг-репорты", "docs/testing, 4 дефекта"),
    ("Повторное тестирование", "re-testing после исправлений"),
    ("pytest-тесты", "184 теста"),
    ("*.exe собран", "PyInstaller, TextSimModel.exe"),
]


def add_checklist() -> None:
    rows = [["Требование", "Реализация"]]
    rows.extend([[left, right] for left, right in CHECKLIST])
    add_table("Соответствие требованиям к программному обеспечению", rows, widths=[5.4, 10.8])


# --- сборка ------------------------------------------------------------------


def make_document() -> Document:
    document = Document()

    # стили
    normal = document.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(14)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.first_line_indent = Cm(0)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.space_after = Pt(0)

    for name, size, before, after in (
        ("Heading 1", 14, 0, 12),
        ("Heading 2", 14, 12, 6),
        ("Heading 3", 14, 10, 4),
    ):
        style = document.styles[name]
        style.font.name = FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.font.italic = False
        style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        style.paragraph_format.first_line_indent = Cm(0)
        style.paragraph_format.line_spacing = 1.5
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.alignment = (
            WD_ALIGN_PARAGRAPH.CENTER if name == "Heading 1" else WD_ALIGN_PARAGRAPH.LEFT
        )
        if name == "Heading 1":
            style.paragraph_format.page_break_before = True

    section = document.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(0)
    section.right_margin = Cm(0)
    section.top_margin = Cm(0)
    section.bottom_margin = Cm(0)

    return document


def add_title_page(document: Document) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    if TITLE_IMAGE.exists():
        paragraph.add_run().add_picture(str(TITLE_IMAGE), width=Cm(20.0), height=Cm(28.28))
    else:
        run = paragraph.add_run("[титульный лист]")
        set_run_font(run, size=14)

    main = document.add_section(WD_SECTION.NEW_PAGE)
    main.page_width = Cm(21)
    main.page_height = Cm(29.7)
    main.left_margin = Cm(3)
    main.right_margin = Cm(1.5)
    main.top_margin = Cm(2)
    main.bottom_margin = Cm(2)
    add_page_number_footer(main)


def add_toc(document: Document) -> None:
    from docx.enum.style import WD_STYLE_TYPE

    for name, left in (("TOC 1", Cm(0)), ("TOC 2", Cm(0.75))):
        try:
            style = document.styles[name]
        except KeyError:
            style = document.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = document.styles["Normal"]
        style.font.name = FONT
        style.font.size = Pt(14)
        style.paragraph_format.first_line_indent = Cm(0)
        style.paragraph_format.left_indent = left
        style.paragraph_format.right_indent = Cm(0)
        style.paragraph_format.line_spacing = 1.5
        style.paragraph_format.space_after = Pt(0)
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    heading = document.add_paragraph()
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.paragraph_format.first_line_indent = Cm(0)
    heading.paragraph_format.space_after = Pt(12)
    run = heading.add_run("СОДЕРЖАНИЕ")
    set_run_font(run, size=14, bold=True)

    paragraph = document.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0)
    field(paragraph, 'TOC \\o "1-2" \\h \\z \\u', "Оглавление обновляется при открытии документа")

    settings = document.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)


def parse_table(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells if cell):
            continue
        rows.append(cells)
    return rows


def build_content(document: Document) -> None:
    global in_bibliography
    files = sorted(CONTENT_DIR.glob("*.md"))
    for path in files:
        lines = path.read_text(encoding="utf-8").splitlines()
        index = 0
        while index < len(lines):
            line = lines[index].rstrip()

            if not line.strip():
                index += 1
                continue

            if line.startswith("### "):
                if in_landscape:
                    end_landscape()
                paragraph = document.add_paragraph(style="Heading 3")
                add_inline(paragraph, line[4:], size=14, bold=True)
                index += 1
                continue

            if line.startswith("## "):
                if in_landscape:
                    end_landscape()
                paragraph = document.add_paragraph(style="Heading 2")
                add_inline(paragraph, line[3:], size=14, bold=True)
                index += 1
                continue

            if line.startswith("# "):
                if in_landscape:
                    end_landscape()
                title = line[2:].strip()
                in_bibliography = title.startswith("СПИСОК")
                paragraph = document.add_paragraph(style="Heading 1")
                add_inline(paragraph, title, size=14, bold=True)
                index += 1
                continue

            if line.startswith("!fig "):
                payload = line[5:].strip()
                if "|" in payload:
                    file_part, caption = (part.strip() for part in payload.split("|", 1))
                else:
                    file_part, caption = payload, ""
                add_picture(PROJECT_ROOT / file_part, caption)
                index += 1
                continue

            if line.startswith("!table "):
                if in_landscape:
                    end_landscape()
                caption = line[7:].strip()
                block = []
                index += 1
                while index < len(lines) and lines[index].strip().startswith("|"):
                    block.append(lines[index])
                    index += 1
                add_table(caption, parse_table(block))
                continue

            if line.startswith("!code "):
                if in_landscape:
                    end_landscape()
                caption = line[6:].strip()
                index += 1
                if index < len(lines) and lines[index].strip().startswith("```"):
                    index += 1
                code_lines = []
                while index < len(lines) and not lines[index].strip().startswith("```"):
                    code_lines.append(lines[index])
                    index += 1
                index += 1
                add_code(caption, "\n".join(code_lines))
                continue

            if line.strip() == "!loc":
                add_loc_table()
                index += 1
                continue

            if line.strip() == "!gitlog":
                add_gitlog()
                index += 1
                continue

            if line.strip() == "!mockups":
                add_mockup_table()
                index += 1
                continue

            if line.strip() == "!checklist":
                add_checklist()
                index += 1
                continue

            if line.strip().startswith("$$") and line.strip().endswith("$$"):
                add_math(line.strip()[2:-2])
                index += 1
                continue

            if line.startswith("- "):
                if in_landscape:
                    end_landscape()
                paragraph = document.add_paragraph()
                paragraph.paragraph_format.first_line_indent = Cm(-0.6)
                paragraph.paragraph_format.left_indent = Cm(1.5)
                paragraph.paragraph_format.space_after = Pt(0)
                add_inline(paragraph, "•\t" + line[2:])
                index += 1
                continue

            if in_landscape:
                end_landscape()

            numbered = re.match(r"^(\d+)\.\s+(.*)$", line)
            if numbered:
                paragraph = document.add_paragraph()
                paragraph.paragraph_format.left_indent = Cm(1.25)
                paragraph.paragraph_format.first_line_indent = Cm(-0.75)
                paragraph.paragraph_format.space_after = Pt(0)
                add_inline(paragraph, f"{numbered.group(1)}.\t{numbered.group(2)}")
                index += 1
                continue

            paragraph = document.add_paragraph()
            if in_bibliography:
                paragraph.paragraph_format.first_line_indent = Cm(-1.25)
                paragraph.paragraph_format.left_indent = Cm(1.25)
            else:
                paragraph.paragraph_format.first_line_indent = Cm(1.5)
            add_inline(paragraph, line)
            index += 1


def main() -> None:
    global OUT
    document = make_document()
    OUT = document
    add_title_page(document)
    add_toc(document)
    build_content(document)
    if in_landscape:
        end_landscape()
    document.core_properties.author = "Иванова Илона Идибековна"
    document.core_properties.title = "Отчёт по преддипломной практике"
    document.core_properties.subject = "Анализ схожести текстов методами NLP и ML"
    document.save(OUTPUT)
    print("сохранён:", OUTPUT)
    print("рисунков:", figure_no, "| таблиц:", table_no, "| листингов:", listing_no)


if __name__ == "__main__":
    main()
