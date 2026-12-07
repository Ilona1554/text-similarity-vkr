"""Векторные схемы для отчёта по преддипломной практике.

Результат: docs/report/diagrams/*.svg (вектор) и *.png (для вставки в DOCX).
Запуск: python scripts/make_report_diagrams.py
"""
from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "docs" / "report" / "diagrams"

INK = "#1e293b"
MUTED = "#475569"
LINE = "#94a3b8"
GRID = "#cbd5e1"
BLUE = "#2563eb"
BLUE_SOFT = "#dbeafe"
GREEN = "#15803d"
GREEN_SOFT = "#dcfce7"
AMBER = "#b45309"
AMBER_SOFT = "#fef3c7"
VIOLET = "#6d28d9"
VIOLET_SOFT = "#ede9fe"
ROSE = "#be123c"
ROSE_SOFT = "#ffe4e6"
GREY_SOFT = "#f1f5f9"
WHITE = "#ffffff"

FONT = "Arial, Helvetica, sans-serif"


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def start(width: int, height: int, title: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}">',
        "<defs>",
        '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#334155"/></marker>',
        '<marker id="arrow-blue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#2563eb"/></marker>',
        "</defs>",
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
    ]


def finish(parts: list[str]) -> str:
    parts.append("</svg>")
    return "".join(parts)


def rect(
    x: float, y: float, w: float, h: float,
    fill: str = WHITE, stroke: str = LINE, rx: float = 8, dash: str | None = None,
    width: float = 1.4,
) -> str:
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{width}"{extra}/>'
    )


def text(
    x: float, y: float, value: str, size: float = 13, fill: str = INK,
    weight: str = "normal", anchor: str = "middle",
) -> str:
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def box(
    x: float, y: float, w: float, h: float, lines: list[str],
    fill: str = WHITE, stroke: str = LINE, size: float = 13, rx: float = 8,
    weight: str = "normal",
) -> str:
    parts = [rect(x, y, w, h, fill=fill, stroke=stroke, rx=rx)]
    line_height = size + 6
    start_y = y + h / 2 - (len(lines) - 1) * line_height / 2 + size / 3
    for index, line in enumerate(lines):
        parts.append(text(x + w / 2, start_y + index * line_height, line, size=size, weight=weight))
    return "".join(parts)


def arrow(
    x1: float, y1: float, x2: float, y2: float,
    label: str = "", color: str = "#334155", dash: str | None = None,
    label_dx: float = 0, label_dy: float = -7, width: float = 1.6,
) -> str:
    marker = "arrow-blue" if color == BLUE else "arrow"
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    parts = [
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="{width}" marker-end="url(#{marker})"{extra}/>'
    ]
    if label:
        parts.append(
            f'<text x="{(x1 + x2) / 2 + label_dx}" y="{(y1 + y2) / 2 + label_dy}" '
            f'font-size="11" fill="{MUTED}" text-anchor="middle" paint-order="stroke" '
            f'stroke="#ffffff" stroke-width="4">{esc(label)}</text>'
        )
    return "".join(parts)


def label(x: float, y: float, value: str, size: float = 11, fill: str = MUTED, anchor: str = "middle") -> str:
    return text(x, y, value, size=size, fill=fill, anchor=anchor)


def table_box(
    x: float, y: float, w: float, title: str, rows: list[str],
    fill: str = WHITE, header_fill: str = BLUE_SOFT, size: float = 11,
    row_h: float = 18,
) -> str:
    header_h = 26
    height = header_h + row_h * len(rows) + 6
    parts = [
        rect(x, y, w, height, fill=fill, stroke=LINE, rx=6, width=1.2),
        f'<path d="M {x} {y + header_h} L {x + w} {y + header_h}" stroke="{LINE}" stroke-width="1"/>',
        text(x + w / 2, y + 18, title, size=size + 1, weight="bold"),
    ]
    for index, row in enumerate(rows):
        parts.append(text(x + 8, y + header_h + row_h * index + 13, row, size=size, anchor="start"))
    return "".join(parts)


# --- 1. IDEF0: контекстная диаграмма A-0 ------------------------------------


def idef0_context() -> str:
    parts = start(900, 520, "Рисунок — IDEF0 AS IS: контекстная диаграмма A-0")
    parts.append(box(310, 200, 280, 120, ["Проверить текстовый", "документ на заимствования"], fill=BLUE_SOFT, stroke=BLUE, size=15, weight="bold"))
    parts.append(arrow(40, 250, 310, 250, "Документ, требования", label_dy=-8))
    parts.append(arrow(450, 60, 450, 200, "Регламент, пороги", label_dx=70, label_dy=0))
    parts.append(arrow(450, 460, 450, 320, "TextSim, эксперт", label_dx=72, label_dy=0))
    parts.append(arrow(590, 260, 860, 260, "Отчёт, решение", label_dy=-8))
    parts.append(label(60, 235, "Вход", anchor="start"))
    parts.append(label(470, 90, "Управление", anchor="start"))
    parts.append(label(470, 440, "Механизм", anchor="start"))
    parts.append(label(860, 245, "Выход", anchor="end"))
    return finish(parts)


# --- 2. IDEF0: декомпозиция A0 ----------------------------------------------


def idef0_decomposition() -> str:
    parts = start(1120, 700, "Рисунок — IDEF0 AS IS: декомпозиция процесса A0")
    w, h = 250, 90
    blocks = [
        (70, 120, ["A1. Подготовить", "документ"]),
        (400, 120, ["A2. Сравнить", "с источниками"]),
        (730, 120, ["A3. Оценить", "пересказ моделью"]),
        (730, 330, ["A4. Сформировать", "вердикт"]),
        (400, 330, ["A5. Оформить", "отчёт"]),
        (400, 540, ["A6. Принять", "решение"]),
    ]
    for x, y, lines in blocks:
        parts.append(box(x, y, w, h, lines, fill=BLUE_SOFT, stroke=BLUE, size=14, weight="bold"))

    parts.append(arrow(20, 165, 70, 165))
    parts.append(arrow(320, 165, 400, 165, "текст"))
    parts.append(arrow(650, 165, 730, 165, "признаки"))
    parts.append(arrow(855, 210, 855, 330, "оценка", label_dx=42, label_dy=0))
    parts.append(arrow(730, 375, 650, 375, "вердикт"))
    parts.append(arrow(525, 420, 525, 540, "отчёт"))
    parts.append(arrow(400, 585, 250, 585, "решение", label_dy=16))

    parts.append(arrow(500, 50, 500, 120, "регламент", label_dx=55))
    parts.append(arrow(855, 50, 855, 120, "порог", label_dx=38))
    parts.append(arrow(855, 470, 855, 420, "TextSim", label_dx=52, label_dy=4))
    parts.append(arrow(700, 640, 650, 585, "эксперт", label_dy=14))

    parts.append(label(24, 148, "Вход", anchor="start"))
    parts.append(label(240, 612, "Выход", anchor="end"))
    return finish(parts)


# --- 3. DFD ------------------------------------------------------------------


def dfd() -> str:
    parts = start(1080, 660, "Рисунок — DFD AS IS: потоки данных процесса проверки")
    parts.append(box(30, 120, 150, 70, ["Автор"], fill=GREEN_SOFT, stroke=GREEN, size=14))
    parts.append(box(30, 280, 150, 70, ["Эксперт"], fill=GREEN_SOFT, stroke=GREEN, size=14))
    parts.append(box(30, 440, 150, 70, ["Администратор"], fill=GREEN_SOFT, stroke=GREEN, size=14))

    parts.append(box(270, 100, 220, 78, ["1. Извлечь и", "нормализовать текст"], fill=BLUE_SOFT, stroke=BLUE))
    parts.append(box(270, 240, 220, 78, ["2. Сравнить", "с источниками"], fill=BLUE_SOFT, stroke=BLUE))
    parts.append(box(270, 380, 220, 78, ["3. Оценить", "пересказ моделью"], fill=BLUE_SOFT, stroke=BLUE))
    parts.append(box(270, 520, 220, 78, ["4. Сформировать", "вердикт и отчёт"], fill=BLUE_SOFT, stroke=BLUE))

    parts.append(box(630, 100, 190, 78, ["D1. Документы"], fill=AMBER_SOFT, stroke=AMBER))
    parts.append(box(630, 240, 190, 78, ["D2. Проверки"], fill=AMBER_SOFT, stroke=AMBER))
    parts.append(box(630, 380, 190, 78, ["D3. Модели"], fill=AMBER_SOFT, stroke=AMBER))
    parts.append(box(630, 520, 190, 78, ["D4. Отчёты"], fill=AMBER_SOFT, stroke=AMBER))

    parts.append(box(900, 300, 150, 90, ["Отчёт", "DOCX / XLSX"], fill=ROSE_SOFT, stroke=ROSE, size=12))

    parts.append(arrow(180, 155, 270, 140, "файл"))
    parts.append(arrow(490, 140, 630, 140, "текст"))
    parts.append(arrow(630, 180, 490, 270, "источники"))
    parts.append(arrow(380, 318, 380, 380, "пара текстов"))
    parts.append(arrow(630, 418, 490, 418, "модель"))
    parts.append(arrow(380, 458, 380, 520, "вероятность"))
    parts.append(arrow(490, 320, 630, 300, "метрики"))
    parts.append(arrow(490, 558, 630, 558, "результат"))
    parts.append(arrow(820, 558, 900, 558, "файл"))
    parts.append(arrow(490, 320, 630, 300, "сохранить"))
    parts.append(arrow(180, 315, 270, 290, "запрос"))
    parts.append(arrow(180, 475, 270, 440, "датасет"))
    parts.append(arrow(820, 140, 900, 320, "", color=BLUE, dash="4 4"))
    return finish(parts)


# --- 4. BPMN AS IS -----------------------------------------------------------


def lane_frame(parts: list[str], x: float, y: float, w: float, h: float, title: str) -> None:
    parts.append(rect(x, y, w, h, fill=GREY_SOFT, stroke=LINE, rx=6))
    parts.append(rect(x, y, 150, h, fill=WHITE, stroke=LINE, rx=6))
    parts.append(text(x + 75, y + h / 2 + 5, title, size=13, weight="bold"))


def bpmn_as_is() -> str:
    parts = start(1120, 620, "Рисунок — BPMN AS IS: проверка работы вручную")
    lane_frame(parts, 40, 70, 1040, 150, "Автор")
    lane_frame(parts, 40, 220, 1040, 150, "Эксперт")
    lane_frame(parts, 40, 370, 1040, 150, "Кафедра")

    parts.append(f'<circle cx="230" cy="145" r="18" fill="{GREEN}" />')
    parts.append(text(230, 150, "старт", size=9, fill=WHITE))
    parts.append(box(290, 115, 170, 60, ["Подготовить", "работу"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(box(510, 115, 170, 60, ["Передать", "работу"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(arrow(248, 145, 290, 145))
    parts.append(arrow(460, 145, 510, 145))

    parts.append(box(740, 265, 180, 60, ["Проверить вручную", "по источникам"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(arrow(680, 175, 740, 265, "работа"))
    parts.append(f'<path d="M 920 295 L 990 295 L 1025 330 L 990 365 L 920 365 L 885 330 Z" fill="{AMBER_SOFT}" stroke="{AMBER}"/>')
    parts.append(text(955, 335, "замечания?", size=10, weight="bold"))
    parts.append(arrow(830, 325, 885, 330))

    parts.append(box(700, 415, 200, 60, ["Оформить", "заключение"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(arrow(955, 365, 900, 415, "да"))
    parts.append(box(955, 415, 120, 60, ["Вернуть", "автору"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(arrow(1025, 365, 1015, 415, "нет"))

    parts.append(box(290, 415, 170, 60, ["Утвердить", "решение"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(arrow(700, 445, 460, 445))
    parts.append(arrow(290, 445, 225, 445))
    parts.append(f'<circle cx="205" cy="445" r="18" fill="{ROSE}" />')
    parts.append(text(205, 450, "конец", size=9, fill=WHITE))
    return finish(parts)


# --- 5. BPMN TO BE -----------------------------------------------------------


def bpmn_to_be() -> str:
    parts = start(1120, 660, "Рисунок — BPMN TO BE: проверка с TextSim")
    lane_frame(parts, 40, 70, 1040, 150, "Автор")
    lane_frame(parts, 40, 220, 1040, 150, "Система")
    lane_frame(parts, 40, 370, 1040, 190, "Эксперт, автор")

    parts.append(f'<circle cx="235" cy="145" r="18" fill="{GREEN}" />')
    parts.append(text(235, 150, "старт", size=9, fill=WHITE))
    parts.append(box(285, 115, 160, 60, ["Загрузить", "документ"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(box(485, 115, 160, 60, ["Выбрать пару", "или источник"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(arrow(253, 145, 285, 145))
    parts.append(arrow(445, 145, 485, 145))

    parts.append(box(285, 265, 180, 60, ["Извлечь текст,", "нормализовать"], fill=BLUE_SOFT, stroke=BLUE, size=12))
    parts.append(box(505, 265, 180, 60, ["Метрики +", "ML-вердикт"], fill=BLUE_SOFT, stroke=BLUE, size=12))
    parts.append(box(725, 265, 170, 60, ["Сохранить", "результат"], fill=BLUE_SOFT, stroke=BLUE, size=12))
    parts.append(arrow(645, 175, 375, 265, "документ"))
    parts.append(arrow(465, 295, 505, 295, "текст"))
    parts.append(arrow(685, 295, 725, 295, "оценка"))

    parts.append(f'<path d="M 965 265 L 1030 265 L 1060 300 L 1030 335 L 965 335 L 935 300 Z" fill="{AMBER_SOFT}" stroke="{AMBER}"/>')
    parts.append(text(997, 305, "уверена?", size=10, weight="bold"))
    parts.append(arrow(895, 295, 935, 300))

    parts.append(box(500, 430, 220, 70, ["Сформировать", "отчёт и вердикт"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(arrow(997, 335, 660, 430, "да"))

    parts.append(box(780, 430, 220, 70, ["Проверить спорные", "случаи вручную"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(arrow(1035, 335, 910, 430, "нет"))
    parts.append(arrow(780, 465, 720, 465, "уточнение"))

    parts.append(box(250, 430, 210, 70, ["Скачать отчёт,", "история проверок"], fill=WHITE, stroke=BLUE, size=12))
    parts.append(arrow(500, 465, 460, 465))
    parts.append(arrow(250, 465, 220, 465))
    parts.append(f'<circle cx="200" cy="465" r="18" fill="{ROSE}" />')
    parts.append(text(200, 470, "конец", size=9, fill=WHITE))
    return finish(parts)


# --- 6. Архитектура ----------------------------------------------------------


def architecture() -> str:
    parts = start(1080, 700, "Рисунок — Архитектура веб-сервиса TextSim")
    layers = [
        (70, "Клиент", ["Браузер: Chrome, Firefox,", "Edge, Яндекс.Браузер"], BLUE_SOFT, BLUE),
        (180, "Веб-слой (Django 5.1)", ["accounts · core · documents · similarity · ml · reports", "шаблоны Bootstrap 5, REST API"], GREEN_SOFT, GREEN),
        (290, "Прикладная логика", ["метрики схожести, фрагменты,", "гибридный вердикт, отчёты"], AMBER_SOFT, AMBER),
        (400, "ML-слой", ["model1.pkl (лексическая)", "model2.pkl + rubert-tiny2 (DL)"], VIOLET_SOFT, VIOLET),
        (510, "Данные", ["PostgreSQL 16: 12 таблиц", "media: файлы и отчёты"], ROSE_SOFT, ROSE),
    ]
    for y, title, lines, fill, stroke in layers:
        parts.append(rect(180, y, 720, 82, fill=fill, stroke=stroke))
        parts.append(text(210, y + 30, title, size=14, weight="bold", anchor="start"))
        for index, line in enumerate(lines):
            parts.append(text(210, y + 54 + index * 17, line, size=11, fill=MUTED, anchor="start"))

    for y in (152, 262, 372, 482):
        parts.append(arrow(540, y, 540, y + 28))

    parts.append(box(50, 290, 110, 64, ["Render", "free tier"], fill=WHITE, stroke=LINE, size=11))
    parts.append(box(930, 180, 120, 64, ["HTTPS", "CSRF"], fill=WHITE, stroke=LINE, size=11))
    parts.append(arrow(160, 322, 180, 322))
    parts.append(arrow(900, 212, 930, 212))

    parts.append(box(930, 400, 130, 96, ["Hugging Face", "rubert-tiny2", "(локально)"], fill=WHITE, stroke=LINE, size=11))
    parts.append(arrow(900, 440, 930, 440, "эмбеддинги"))

    parts.append(box(930, 540, 130, 84, ["pg_dump", "резервные", "копии"], fill=WHITE, stroke=LINE, size=11))
    parts.append(arrow(900, 560, 930, 560))
    return finish(parts)


# --- 7. ER концептуальная ----------------------------------------------------


def er_conceptual() -> str:
    parts = start(1080, 720, "Рисунок — ER-модель: концептуальный уровень")
    positions = {
        "user": (100, 100, 170, 56, "Пользователь"),
        "doc": (420, 100, 170, 56, "Документ"),
        "cmp": (760, 100, 170, 56, "Проверка"),
        "dataset": (100, 320, 170, 56, "Датасет"),
        "model": (420, 320, 170, 56, "Модель"),
        "frag": (760, 320, 170, 56, "Фрагмент"),
        "feedback": (100, 540, 170, 56, "Обращение"),
        "report": (760, 540, 170, 56, "Отчёт"),
    }
    for x, y, w, h, title in positions.values():
        parts.append(box(x, y, w, h, [title], fill=BLUE_SOFT, stroke=BLUE, size=14, weight="bold"))

    def diamond(cx: float, cy: float, title: str, w: float = 96, h: float = 48) -> None:
        parts.append(
            f'<path d="M {cx} {cy - h / 2} L {cx + w / 2} {cy} L {cx} {cy + h / 2} '
            f'L {cx - w / 2} {cy} Z" fill="{AMBER_SOFT}" stroke="{AMBER}"/>'
        )
        parts.append(text(cx, cy + 4, title, size=10))

    # Пользователь — Документ
    diamond(345, 128, "владеет")
    parts.append(arrow(270, 128, 297, 128))
    parts.append(arrow(393, 128, 420, 128))
    parts.append(label(345, 88, "1 : N"))

    # Документ — Проверка
    diamond(675, 128, "сравнивает")
    parts.append(arrow(590, 128, 627, 128))
    parts.append(arrow(723, 128, 760, 128))
    parts.append(label(675, 88, "1 : N"))

    # Датасет — Модель
    diamond(345, 348, "обучает")
    parts.append(arrow(270, 348, 297, 348))
    parts.append(arrow(393, 348, 420, 348))
    parts.append(label(345, 388, "1 : N"))

    # Модель — Проверка (диагональ)
    diamond(610, 238, "применяется")
    parts.append(arrow(505, 320, 610, 270))
    parts.append(arrow(610, 206, 755, 145))
    parts.append(label(565, 300, "N : 1", anchor="end"))

    # Проверка — Фрагмент (вертикаль)
    diamond(845, 238, "содержит")
    parts.append(arrow(845, 156, 845, 214))
    parts.append(arrow(845, 262, 845, 320))
    parts.append(label(902, 250, "1 : N", anchor="start"))

    # Проверка — Отчёт (обход справа)
    diamond(985, 370, "порождает")
    parts.append(arrow(930, 156, 985, 346))
    parts.append(arrow(985, 394, 930, 540))
    parts.append(label(1015, 300, "1 : N", anchor="end"))

    # Пользователь — Обращение (обход слева)
    diamond(35, 370, "оставляет", w=70, h=48)
    parts.append(arrow(100, 156, 35, 346))
    parts.append(arrow(35, 394, 100, 540))
    parts.append(label(22, 300, "1 : N", anchor="end"))
    return finish(parts)


# --- 8. ER логическая --------------------------------------------------------


LOGICAL = [
    ("accounts_user", ["PK id", "username", "role", "email", "organization"]),
    ("documents_document", ["PK id", "FK owner_id", "title", "content_hash", "is_corpus"]),
    ("documents_documentchunk", ["PK id", "FK document_id", "index", "char_start", "char_end"]),
    ("similarity_comparison", ["PK id", "FK owner_id", "FK left_document_id", "FK right_document_id", "verdict"]),
    ("similarity_matchfragment", ["PK id", "FK comparison_id", "similarity", "text"]),
    ("ml_dataset", ["PK id", "name", "slug", "rows", "FK created_by_id"]),
    ("ml_mlmodel", ["PK id", "name/version", "kind", "file", "is_active"]),
    ("ml_trainingrun", ["PK id", "FK dataset_id", "FK model_id", "status"]),
    ("ml_metric", ["PK id", "FK training_run_id", "name", "value"]),
    ("reports_generatedreport", ["PK id", "FK owner_id", "FK comparison_id", "format"]),
    ("core_feedback", ["PK id", "FK user_id", "subject", "status"]),
    ("core_auditlog", ["PK id", "FK user_id", "action", "created_at"]),
]


def er_logical() -> str:
    parts = start(1180, 780, "Рисунок — ER-модель: логический уровень (12 таблиц)")
    cols, rows = 4, 3
    w, row_h = 265, 18
    x0, y0 = 30, 70
    gap_x, gap_y = 25, 18
    for index, (title, fields) in enumerate(LOGICAL):
        col = index % cols
        row = index // cols
        x = x0 + col * (w + gap_x)
        y = y0 + row * (26 + row_h * 5 + 6 + gap_y)
        parts.append(table_box(x, y, w, title, fields, size=10, row_h=row_h))
    parts.append(label(30, 762, "PK — первичный ключ, FK — внешний ключ. Полный перечень полей — в приложении.", anchor="start"))
    return finish(parts)


# --- 9. ER физическая --------------------------------------------------------


PHYSICAL = [
    ("accounts_user", ["id bigserial PK", "username varchar(150) UNIQUE", "role varchar(16)", "email varchar(254)", "date_joined timestamptz"]),
    ("documents_document", ["id bigserial PK", "owner_id bigint FK", "title varchar(255)", "content text", "content_hash varchar(64) idx"]),
    ("documents_documentchunk", ["id bigserial PK", "document_id bigint FK", "index int", "text text", "char_start/end int"]),
    ("similarity_comparison", ["id bigserial PK", "owner_id bigint FK", "scores jsonb", "probability double", "verdict varchar(16)"]),
    ("similarity_matchfragment", ["id bigserial PK", "comparison_id bigint FK", "left/right_start int", "similarity double", "text text"]),
    ("ml_dataset", ["id bigserial PK", "name varchar(255)", "slug varchar(64) idx", "rows int", "positive_ratio double"]),
    ("ml_mlmodel", ["id bigserial PK", "name varchar(255)", "version varchar(32)", "kind varchar(16)", "is_active bool idx"]),
    ("ml_trainingrun", ["id bigserial PK", "dataset_id bigint FK", "model_id bigint FK", "status varchar(16)", "log text"]),
    ("ml_metric", ["id bigserial PK", "training_run_id bigint FK", "name varchar(64)", "value double"]),
    ("reports_generatedreport", ["id bigserial PK", "owner_id bigint FK", "comparison_id bigint FK", "format varchar(8)", "file varchar(100)"]),
    ("core_feedback", ["id bigserial PK", "user_id bigint FK", "email varchar(254)", "status varchar(16)", "processed_at timestamptz"]),
    ("core_auditlog", ["id bigserial PK", "user_id bigint FK", "action varchar(64) idx", "details jsonb", "ip_address inet"]),
]


def er_physical() -> str:
    parts = start(1180, 800, "Рисунок — ER-модель: физический уровень PostgreSQL")
    cols, w, row_h = 4, 265, 18
    x0, y0 = 30, 70
    gap_x, gap_y = 25, 16
    for index, (title, fields) in enumerate(PHYSICAL):
        col = index % cols
        row = index // cols
        x = x0 + col * (w + gap_x)
        y = y0 + row * (26 + row_h * 5 + 6 + gap_y)
        parts.append(table_box(x, y, w, title, fields, fill="#fbfdff", header_fill=GREEN_SOFT, size=10, row_h=row_h))
    parts.append(label(30, 782, "Индексы: content_hash, created_at, is_corpus, is_active, status, action. Типы приведены к PostgreSQL.", anchor="start"))
    return finish(parts)


DIAGRAMS = {
    "01_idef0_context": idef0_context,
    "02_idef0_decomposition": idef0_decomposition,
    "03_dfd": dfd,
    "04_bpmn_as_is": bpmn_as_is,
    "05_bpmn_to_be": bpmn_to_be,
    "06_architecture": architecture,
    "07_er_conceptual": er_conceptual,
    "08_er_logical": er_logical,
    "09_er_physical": er_physical,
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, builder in DIAGRAMS.items():
        path = OUT_DIR / f"{name}.svg"
        path.write_text(builder(), encoding="utf-8")
        print("создан", path.name)


if __name__ == "__main__":
    main()
