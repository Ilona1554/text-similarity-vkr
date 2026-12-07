"""Генерация векторных прототипов (wireframes) страниц для отчёта.

Результат: docs/mockups/svg/*.svg и docs/mockups/index.html.
Запуск: python scripts/make_wireframes.py
"""
from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "docs" / "mockups" / "svg"

W, H = 1280, 860
HEADER_H = 56
SIDEBAR_W = 220

INK = "#1e293b"
MUTED = "#64748b"
LINE = "#cbd5e1"
BG = "#f8fafc"
CARD = "#ffffff"
ACCENT = "#0d6efd"
ACCENT_SOFT = "#dbeafe"
OK = "#198754"
OK_SOFT = "#d1e7dd"

NAV = [
    "Главная",
    "Проверка пары",
    "Поиск по источникам",
    "Документы",
    "Данные для обучения",
    "Обучение модели",
    "Модели",
    "Метрики качества",
    "История проверок",
    "Личный кабинет",
    "Администрирование",
    "Справка",
    "Обратная связь",
]


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )


def rect(x, y, w, h, fill=CARD, stroke=LINE, rx=8, sw=1, dash=None):
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"{dash_attr}/>'
    )


def text(x, y, value, size=13, fill=INK, weight="normal", anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-family="Segoe UI, Arial, sans-serif" font-size="{size}" '
        f'fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def line(x1, y1, x2, y2, stroke=LINE, sw=1, dash=None):
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{dash_attr}/>'


def lines_block(x, y, w, count=3, gap=9, color=LINE, last_ratio=0.6):
    parts = []
    for index in range(count):
        width = w if index < count - 1 else w * last_ratio
        parts.append(rect(x, y + index * gap, width, 4, fill=color, stroke="none", rx=2))
    return "".join(parts)


def button(x, y, label, primary=True, w=150, h=34):
    fill = ACCENT if primary else CARD
    stroke = ACCENT if primary else LINE
    color = "#ffffff" if primary else INK
    return rect(x, y, w, h, fill=fill, stroke=stroke) + text(
        x + w / 2, y + h / 2 + 4, label, size=12, fill=color, weight="600", anchor="middle"
    )


def field(x, y, w, label, h=36, dashed=False):
    return (
        text(x, y - 6, label, size=11, fill=MUTED)
        + rect(x, y, w, h, fill="#ffffff", stroke=LINE, dash="4 3" if dashed else None)
        + text(x + 10, y + h / 2 + 4, "…", size=12, fill="#94a3b8")
    )


def table(x, y, w, headers, rows=6, row_h=34, widths=None):
    parts = [rect(x, y, w, 32, fill="#f1f5f9", stroke=LINE, rx=6)]
    widths = widths or [w / len(headers)] * len(headers)
    offset = x
    for header, width in zip(headers, widths):
        parts.append(text(offset + 10, y + 21, header, size=11, fill=MUTED, weight="600"))
        offset += width
    for index in range(rows):
        row_y = y + 32 + index * row_h
        parts.append(rect(x, row_y, w, row_h, fill=CARD, stroke=LINE, rx=0))
        parts.append(lines_block(x + 10, row_y + row_h / 2 - 4, widths[0] - 30, count=2, gap=8))
        offset = x
        for width in widths[1:]:
            parts.append(rect(offset + 10, row_y + row_h / 2 - 4, min(width - 30, 90), 6, fill=LINE, stroke="none", rx=3))
            offset += width
    return "".join(parts)


def stat_card(x, y, w, h, label, value):
    return (
        rect(x, y, w, h)
        + text(x + 16, y + 22, label, size=11, fill=MUTED)
        + text(x + 16, y + h - 16, value, size=24, fill=INK, weight="700")
    )


def shell(title: str, body: str, active: str = "Главная") -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        rect(0, 0, W, H, fill=BG, stroke="none", rx=0),
        # header
        rect(0, 0, W, HEADER_H, fill=ACCENT, stroke="none", rx=0),
        text(20, 35, "TextSim", size=18, fill="#ffffff", weight="700"),
        text(110, 34, "анализ схожести текстов", size=12, fill="#dbeafe"),
        text(W - 20, 34, "Администратор  ·  Выйти", size=12, fill="#ffffff", anchor="end"),
        # sidebar
        rect(0, HEADER_H, SIDEBAR_W, H - HEADER_H, fill=CARD, stroke=LINE, rx=0),
    ]
    y = HEADER_H + 24
    for item in NAV:
        is_active = item == active
        if is_active:
            parts.append(rect(12, y - 14, SIDEBAR_W - 24, 30, fill=ACCENT_SOFT, stroke="none"))
        parts.append(text(28, y + 6, item, size=12, fill=ACCENT if is_active else MUTED,
                          weight="600" if is_active else "normal"))
        y += 36

    # breadcrumbs + title
    parts.append(text(SIDEBAR_W + 24, HEADER_H + 26, "Главная  /  " + title, size=11, fill=MUTED))
    parts.append(text(SIDEBAR_W + 24, HEADER_H + 54, title, size=22, fill=INK, weight="700"))
    parts.append(body)
    parts.append("</svg>")
    return "".join(parts)


def page_home() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, w, 210),
        text(x + 24, y + 44, "Сервис анализа схожести текстов", size=26, fill=INK, weight="700"),
        lines_block(x + 24, y + 70, 620, count=3, gap=12),
        button(x + 24, y + 150, "Проверить пару текстов", w=210),
        button(x + 250, y + 150, "Как это работает", primary=False, w=180),
        # 4 cards
    ]
    card_w = (w - 3 * 16) / 4
    for index, (label, hint) in enumerate(
        [("Попарное сравнение", "5 метрик"), ("Поиск по источникам", "BM25"), ("ML-оценка", "вероятность"), ("Отчёты", "DOCX / XLSX")]
    ):
        cx = x + index * (card_w + 16)
        b.append(rect(cx, y + 230, card_w, 120))
        b.append(rect(cx + 16, y + 246, 32, 32, fill=ACCENT_SOFT, stroke="none"))
        b.append(text(cx + 16, y + 300, label, size=13, fill=INK, weight="600"))
        b.append(text(cx + 16, y + 320, hint, size=11, fill=MUTED))
    # steps
    b.append(rect(x, y + 370, w * 0.62, 260))
    b.append(text(x + 20, y + 400, "Как проходит проверка", size=15, fill=INK, weight="700"))
    for index, step in enumerate(["Загрузка документа", "Нормализация текста", "Сравнение и ML-оценка", "Отчёт и история"]):
        sy = y + 425 + index * 46
        b.append(rect(x + 20, sy, 24, 24, fill=ACCENT, stroke="none", rx=12))
        b.append(text(x + 32, sy + 17, str(index + 1), size=11, fill="#ffffff", anchor="middle"))
        b.append(text(x + 56, sy + 17, step, size=12, fill=INK))
    b.append(rect(x + w * 0.64, y + 370, w * 0.36, 260))
    b.append(text(x + w * 0.64 + 20, y + 400, "Технологическая основа", size=15, fill=INK, weight="700"))
    for index, item in enumerate(["Django 5.1", "PostgreSQL 16", "scikit-learn", "rubert-tiny2", "Bootstrap 5"]):
        b.append(text(x + w * 0.64 + 20, y + 430 + index * 30, "•  " + item, size=12, fill=MUTED))
    return shell("Главная", "".join(b), active="Главная")


def page_login() -> str:
    x = SIDEBAR_W + 24
    card_w, card_h = 420, 330
    cx = x + (1012 - card_w) / 2
    b = [
        rect(cx, 190, card_w, card_h),
        text(cx + 28, 235, "Вход в систему", size=20, fill=INK, weight="700"),
        field(cx + 28, 280, card_w - 56, "Имя пользователя"),
        field(cx + 28, 355, card_w - 56, "Пароль"),
        button(cx + 28, 425, "Войти", w=card_w - 56),
        text(cx + 28, 480, "Демонстрационные учётные записи: admin / analyst / user", size=10, fill=MUTED),
    ]
    return shell("Вход", "".join(b), active="Главная")


def page_profile() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = []
    card_w = (w - 2 * 16) / 3
    for index, (label, value) in enumerate([("Мои документы", "12"), ("Проверки", "34"), ("Отчёты", "7")]):
        b.append(stat_card(x + index * (card_w + 16), y, card_w, 92, label, value))
    b.append(rect(x, y + 108, 420, 380))
    b.append(text(x + 20, y + 138, "Данные профиля", size=15, fill=INK, weight="700"))
    for index, label in enumerate(["Фамилия", "Имя", "E-mail", "Организация", "Должность"]):
        b.append(field(x + 20, y + 170 + index * 56, 380, label))
    b.append(button(x + 20, y + 452, "Сохранить", w=140))
    b.append(rect(x + 436, y + 108, w - 436, 180))
    b.append(text(x + 456, y + 138, "Последние документы", size=15, fill=INK, weight="700"))
    b.append(table(x + 456, y + 152, w - 472, ["Название", "Тип", "Слов"], rows=3, widths=[300, 90, 90]))
    b.append(rect(x + 436, y + 304, w - 436, 184))
    b.append(text(x + 456, y + 334, "Последние проверки", size=15, fill=INK, weight="700"))
    b.append(table(x + 456, y + 348, w - 472, ["Тексты", "Вердикт", "Косинус"], rows=3, widths=[320, 120, 100]))
    return shell("Личный кабинет", "".join(b), active="Личный кабинет")


def page_documents_list() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        button(x + w - 190, y - 6, "Загрузить документ", w=190),
        field(x, y + 20, 520, "Поиск по названию и тексту"),
        button(x + 540, y + 20, "Найти", primary=False, w=110),
        table(x, y + 84, w, ["Название", "Тип", "Слов", "Корпус", "Статус", "Дата"], rows=7,
              widths=[420, 70, 20, 90, 110, 130]),
    ]
    return shell("Документы", "".join(b), active="Документы")


def page_upload() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, 600, 340),
        text(x + 24, y + 34, "Загрузка документа", size=18, fill=INK, weight="700"),
        lines_block(x + 24, y + 50, 500, count=2, gap=10),
        field(x + 24, y + 100, 552, "Файл документа (TXT, DOCX, PDF)"),
        field(x + 24, y + 166, 552, "Название (необязательно)"),
        rect(x + 24, y + 226, 16, 16),
        text(x + 48, y + 239, "Сделать источником для поиска", size=12, fill=INK),
        button(x + 24, y + 270, "Загрузить и извлечь текст", w=260),
        rect(x + 624, y, w - 624, 190),
        text(x + 648, y + 34, "Требования к файлу", size=15, fill=INK, weight="700"),
        lines_block(x + 648, y + 56, 320, count=4, gap=14),
        rect(x + 624, y + 208, w - 624, 132),
        text(x + 648, y + 242, "Что произойдёт дальше", size=15, fill=INK, weight="700"),
        lines_block(x + 648, y + 264, 320, count=3, gap=14),
    ]
    return shell("Загрузка документа", "".join(b), active="Документы")


def page_detail() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = []
    card_w = (w - 3 * 16) / 4
    for index, (label, value) in enumerate([("Символов", "8 420"), ("Слов", "1 210"), ("Предложений", "64"), ("Фрагментов", "9")]):
        b.append(stat_card(x + index * (card_w + 16), y, card_w, 84, label, value))
    b.append(rect(x, y + 100, 320, 300))
    b.append(text(x + 20, y + 130, "Параметры", size=15, fill=INK, weight="700"))
    for index, label in enumerate(["Формат", "Размер файла", "Статус", "В корпусе", "Хеш"]):
        b.append(text(x + 20, y + 164 + index * 32, label, size=12, fill=MUTED))
        b.append(text(x + 150, y + 164 + index * 32, "значение", size=12, fill=INK))
    b.append(rect(x + 336, y + 100, w - 336, 300))
    b.append(text(x + 356, y + 130, "Извлечённый текст", size=15, fill=INK, weight="700"))
    b.append(rect(x + 356, y + 146, w - 372, 236, fill="#f1f5f9", stroke=LINE))
    for index in range(8):
        b.append(lines_block(x + 376, y + 170 + index * 24, w - 412, count=1, gap=10))
    return shell("Карточка документа", "".join(b), active="Документы")


def page_compare() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    col_w = (w - 20) / 2
    b = []
    for index, label in enumerate(["Текст 1", "Текст 2"]):
        cx = x + index * (col_w + 20)
        b.append(rect(cx, y, col_w, 430))
        b.append(text(cx + 20, y + 32, label, size=15, fill=INK, weight="700"))
        b.append(field(cx + 20, y + 74, col_w - 40, "Выбрать документ"))
        b.append(rect(cx + 20, y + 130, col_w - 40, 250, fill="#ffffff", stroke=LINE))
        b.append(text(cx + 32, y + 156, "Вставьте текст…", size=12, fill="#94a3b8"))
    b.append(button(x, y + 452, "Сравнить тексты", w=200))
    b.append(text(x + 216, y + 474, "Минимум 30 символов в каждом тексте", size=11, fill=MUTED))
    return shell("Проверка пары текстов", "".join(b), active="Проверка пары")


def page_result() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, w, 66, fill="#fff3cd", stroke="#ffe69c"),
        text(x + 20, y + 26, "Вердикт: Пересказ / высокая близость", size=15, fill=INK, weight="700"),
        text(x + 20, y + 48, "Косинус 0.82 · вложенность 0.74 · фрагментов 6 · вероятность 0.91", size=12, fill=MUTED),
        button(x + w - 330, y + 16, "DOCX", primary=False, w=90),
        button(x + w - 230, y + 16, "XLSX", primary=False, w=90),
        button(x + w - 130, y + 16, "Новая", w=110),
        rect(x, y + 82, 430, 380),
        text(x + 20, y + 112, "Метрики схожести", size=15, fill=INK, weight="700"),
        table(x + 20, y + 128, 390, ["Метрика", "Значение"], rows=8, widths=[290, 100]),
        rect(x + 446, y + 82, w - 446, 380),
        text(x + 466, y + 112, "Текст 1 / Текст 2", size=15, fill=INK, weight="700"),
        rect(x + 466, y + 128, 180, 26, fill=ACCENT_SOFT, stroke="none", rx=4),
        rect(x + 646, y + 128, 180, 26, fill="#e2e8f0", stroke="none", rx=4),
        rect(x + 466, y + 168, w - 482, 280, fill="#f1f5f9", stroke=LINE),
    ]
    for index in range(7):
        b.append(lines_block(x + 486, y + 192 + index * 26, w - 522, count=1, gap=10))
    return shell("Результат проверки", "".join(b), active="Проверка пары")


def page_search() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, w, 180),
        field(x + 20, y + 50, 660, "Текст для поиска"),
        field(x + 700, y + 50, 160, "Результатов"),
        button(x + 880, y + 50, "Найти", w=110),
        table(x, y + 196, w, ["#", "Документ", "Релевантность", "BM25"], rows=6, widths=[50, 560, 240, 120]),
    ]
    return shell("Поиск по источникам", "".join(b), active="Поиск по источникам")


def page_history() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        button(x + w - 180, y - 6, "Новая проверка", w=180),
        table(x, y + 20, w, ["Тексты", "Режим", "Вердикт", "Косинус", "Фрагментов", "Дата", ""], rows=8,
              widths=[360, 110, 130, 90, 100, 110, 90]),
    ]
    return shell("История проверок", "".join(b), active="История проверок")


def page_datasets() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        button(x + w - 190, y - 6, "Загрузить набор", w=190),
        table(x, y + 20, w, ["Название", "Источник", "Пар", "Доля пересказов", "Активен"], rows=4,
              widths=[420, 220, 100, 160, 110]),
        rect(x, y + 200, w, 96, fill="#f1f5f9", stroke=LINE),
        text(x + 20, y + 230, "Формат своего набора: CSV с колонками text1, text2, label", size=12, fill=INK, weight="600"),
        text(x + 20, y + 254, "1 — пересказ, 0 — нет; не менее 30 строк; кодировка UTF-8.", size=11, fill=MUTED),
    ]
    return shell("Данные для обучения", "".join(b), active="Данные для обучения")


def page_train() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, 430, 300),
        text(x + 20, y + 34, "Параметры обучения", size=15, fill=INK, weight="700"),
        field(x + 20, y + 76, 390, "Набор данных"),
        field(x + 20, y + 142, 390, "Тип модели"),
        button(x + 20, y + 210, "Запустить обучение", w=390),
        rect(x + 446, y, w - 446, 300),
        text(x + 466, y + 34, "Последние запуски", size=15, fill=INK, weight="700"),
        table(x + 466, y + 50, w - 478, ["#", "Набор", "Тип", "Статус", "Accuracy"], rows=4,
              widths=[50, 200, 110, 120, 100]),
        rect(x + 446, y + 316, w - 446, 120, fill="#f1f5f9", stroke=LINE),
        text(x + 466, y + 344, "Журнал обучения (обновляется автоматически)", size=11, fill=MUTED),
        lines_block(x + 466, y + 360, 480, count=3, gap=14),
    ]
    return shell("Обучение модели", "".join(b), active="Обучение модели")


def page_models() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, w, 58, fill=OK_SOFT, stroke="#a3cfbb"),
        text(x + 20, y + 24, "Активная модель: ru-lexical v2", size=13, fill=INK, weight="700"),
        text(x + 20, y + 44, "Accuracy 0.7089 · F1 0.7882", size=11, fill=MUTED),
        button(x + w - 330, y + 12, "Загрузить из файла", primary=False, w=190),
        button(x + w - 130, y + 12, "Обучить", w=110),
    ]
    card_w = (w - 16) / 2
    for index in range(4):
        cx = x + (index % 2) * (card_w + 16)
        cy = y + 78 + (index // 2) * 220
        b.append(rect(cx, cy, card_w, 200))
        b.append(text(cx + 20, cy + 30, f"Модель {index + 1}", size=14, fill=INK, weight="700"))
        for row in range(4):
            b.append(text(cx + 20, cy + 60 + row * 26, ["Accuracy", "F1", "ROC-AUC", "Порог"][row], size=11, fill=MUTED))
            b.append(text(cx + 160, cy + 60 + row * 26, "0.76", size=11, fill=INK))
        b.append(button(cx + 20, cy + 148, "Сделать активной", primary=False, w=170))
    return shell("Модели", "".join(b), active="Модели")


def page_metrics() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, w, 150),
        text(x + 20, y + 32, "Сравнение версий", size=15, fill=INK, weight="700"),
        table(x + 20, y + 48, w - 40, ["Версия", "Accuracy", "F1", "ROC-AUC", "CV"], rows=3,
              widths=[520, 150, 120, 130, 140]),
        rect(x, y + 170, (w - 16) / 2, 260),
        text(x + 20, y + 200, "Лексические признаки (RU)", size=14, fill=INK, weight="700"),
        table(x + 20, y + 216, (w - 16) / 2 - 40, ["Метрика", "Значение"], rows=6, widths=[250, 120]),
        rect(x + (w - 16) / 2 + 16, y + 170, (w - 16) / 2, 260),
        text(x + (w - 16) / 2 + 36, y + 200, "+ Эмбеддинги (RU)", size=14, fill=INK, weight="700"),
        table(x + (w - 16) / 2 + 36, y + 216, (w - 16) / 2 - 40, ["Метрика", "Значение"], rows=6, widths=[250, 120]),
    ]
    return shell("Метрики качества", "".join(b), active="Метрики качества")


def page_reports() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [table(x, y, w, ["Отчёт", "Формат", "Автор", "Создан", ""], rows=7, widths=[520, 110, 180, 150, 100])]
    return shell("Отчёты", "".join(b), active="Главная")


def page_admin() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = []
    card_w = (w - 3 * 16) / 4
    for index, (label, value) in enumerate(
        [("Пользователи", "3"), ("Документы", "12"), ("Проверки", "34"), ("Модели", "2")]
    ):
        b.append(stat_card(x + index * (card_w + 16), y, card_w, 92, label, value))
    b.append(rect(x, y + 108, (w - 16) / 2, 300))
    b.append(text(x + 20, y + 138, "Последние пользователи", size=15, fill=INK, weight="700"))
    b.append(table(x + 20, y + 154, (w - 16) / 2 - 40, ["Логин", "Роль", "Дата"], rows=4, widths=[220, 160, 120]))
    b.append(rect(x + (w - 16) / 2 + 16, y + 108, (w - 16) / 2, 300))
    b.append(text(x + (w - 16) / 2 + 36, y + 138, "Последние проверки", size=15, fill=INK, weight="700"))
    b.append(table(x + (w - 16) / 2 + 36, y + 154, (w - 16) / 2 - 40, ["Автор", "Вердикт", "Дата"], rows=4, widths=[160, 200, 120]))
    return shell("Администрирование", "".join(b), active="Администрирование")


def page_help() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [text(x, y - 20, "Назначение, роли, форматы, метрики, частые вопросы", size=12, fill=MUTED)]
    for index, title in enumerate(
        ["Назначение сервиса", "Роли пользователей", "Форматы и ограничения", "Метрики и вердикты", "Частые вопросы"]
    ):
        cy = y + index * 96
        b.append(rect(x, cy, w, 84))
        b.append(text(x + 24, cy + 34, title, size=14, fill=INK, weight="600"))
        b.append(text(x + w - 24, cy + 34, "▾", size=14, fill=MUTED, anchor="end"))
        if index == 0:
            b.append(lines_block(x + 24, cy + 52, w - 60, count=2, gap=12))
    return shell("Справка", "".join(b), active="Справка")


def page_feedback() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, 620, 400),
        text(x + 24, y + 34, "Обратная связь", size=18, fill=INK, weight="700"),
        lines_block(x + 24, y + 50, 520, count=2, gap=10),
        field(x + 24, y + 100, 270, "Имя"),
        field(x + 314, y + 100, 280, "E-mail"),
        field(x + 24, y + 166, 570, "Тема"),
        rect(x + 24, y + 226, 570, 100, fill="#ffffff", stroke=LINE),
        button(x + 24, y + 340, "Отправить", w=160),
        rect(x + 644, y, w - 644, 190),
        text(x + 668, y + 34, "Контакты подразделения", size=15, fill=INK, weight="700"),
        lines_block(x + 668, y + 56, 300, count=4, gap=14),
        rect(x + 644, y + 208, w - 644, 192),
        text(x + 668, y + 242, "Что указать в обращении", size=15, fill=INK, weight="700"),
        lines_block(x + 668, y + 264, 300, count=4, gap=14),
    ]
    return shell("Обратная связь", "".join(b), active="Обратная связь")


def page_feedback_list() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        button(x, y, "Все", primary=True, w=90),
        button(x + 100, y, "Новые", primary=False, w=110),
        button(x + 220, y, "В работе", primary=False, w=120),
        button(x + 350, y, "Закрытые", primary=False, w=120),
        table(
            x, y + 56, w,
            ["Пользователь", "Тема", "Статус", "Создано", ""],
            rows=7,
            widths=[230, 400, 150, 160, 72],
        ),
        text(x, y + 56 + 32 + 7 * 34 + 26, "Всего обращений: 3", size=11, fill=MUTED),
    ]
    return shell("Обращения", "".join(b), active="Администрирование")


def page_feedback_detail() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, 700, 470),
        text(x + 24, y + 36, "Не получается скачать отчёт", size=18, fill=INK, weight="700"),
        text(x + 24, y + 60, "Пользователь · user@example.com · 06.12.2026 21:40", size=11, fill=MUTED),
        rect(x + 24, y + 82, 652, 110, fill="#f8fafc", stroke=LINE),
        lines_block(x + 40, y + 104, 610, count=4, gap=12),
        text(x + 24, y + 226, "Ответ администратора", size=13, fill=INK, weight="600"),
        rect(x + 24, y + 240, 652, 110, fill="#ffffff", stroke=LINE),
        lines_block(x + 40, y + 262, 610, count=3, gap=12),
        button(x + 24, y + 382, "Сохранить ответ", w=190),
        button(x + 228, y + 382, "Закрыть обращение", primary=False, w=200),
        rect(x + 724, y, w - 724, 240),
        text(x + 748, y + 36, "Карточка обращения", size=15, fill=INK, weight="700"),
        text(x + 748, y + 70, "Статус: Новое", size=12, fill=MUTED),
        text(x + 748, y + 98, "Категория: техническая", size=12, fill=MUTED),
        text(x + 748, y + 126, "Обработано: —", size=12, fill=MUTED),
        rect(x + 724, y + 258, w - 724, 212),
        text(x + 748, y + 294, "История", size=15, fill=INK, weight="700"),
        lines_block(x + 748, y + 316, 240, count=4, gap=14),
    ]
    return shell("Обращение", "".join(b), active="Администрирование")


def page_my_feedback() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        table(
            x, y, w,
            ["Тема", "Статус", "Создано", "Ответ", ""],
            rows=5,
            widths=[430, 150, 180, 180, 72],
        ),
        text(x, y + 32 + 5 * 34 + 26, "Показаны ваши обращения. Ответ администратора отображается в карточке.", size=11, fill=MUTED),
    ]
    return shell("Мои обращения", "".join(b), active="Обратная связь")


def page_dataset_upload() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, 640, 430),
        text(x + 24, y + 36, "Загрузка набора данных", size=18, fill=INK, weight="700"),
        field(x + 24, y + 96, 592, "Название набора"),
        field(x + 24, y + 166, 592, "Источник: локальный файл или URL"),
        field(x + 24, y + 236, 592, "CSV-файл (text_1, text_2, label)", dashed=True),
        text(x + 24, y + 306, "Описание", size=11, fill=MUTED),
        rect(x + 24, y + 316, 592, 60, fill="#ffffff", stroke=LINE),
        button(x + 24, y + 394, "Загрузить и проверить", w=230),
        rect(x + 664, y, w - 664, 430),
        text(x + 688, y + 36, "Требования к файлу", size=15, fill=INK, weight="700"),
        lines_block(x + 688, y + 62, 300, count=8, gap=18),
        text(x + 688, y + 250, "После загрузки доступно обучение", size=11, fill=MUTED),
    ]
    return shell("Данные для обучения", "".join(b), active="Данные для обучения")


def page_model_upload() -> str:
    x, y, w = SIDEBAR_W + 24, 130, 1012
    b = [
        rect(x, y, 640, 390),
        text(x + 24, y + 36, "Загрузка модели из файла", size=18, fill=INK, weight="700"),
        field(x + 24, y + 96, 592, "Название модели"),
        field(x + 24, y + 166, 592, "Тип: baseline или DL"),
        field(x + 24, y + 236, 592, "Файл модели (.pkl)", dashed=True),
        button(x + 24, y + 340, "Загрузить модель", w=210),
        rect(x + 664, y, w - 664, 390),
        text(x + 688, y + 36, "Что проверяется", size=15, fill=INK, weight="700"),
        lines_block(x + 688, y + 62, 300, count=7, gap=18),
        text(x + 688, y + 226, "После загрузки модель появится в списке", size=11, fill=MUTED),
    ]
    return shell("Модели", "".join(b), active="Модели")


PAGES = {
    "01_home": ("Главная", page_home),
    "02_login": ("Вход", page_login),
    "03_profile": ("Личный кабинет", page_profile),
    "04_documents_list": ("Документы", page_documents_list),
    "05_document_upload": ("Загрузка документа", page_upload),
    "06_document_detail": ("Карточка документа", page_detail),
    "07_compare": ("Проверка пары текстов", page_compare),
    "08_result": ("Результат проверки", page_result),
    "09_search": ("Поиск по источникам", page_search),
    "10_history": ("История проверок", page_history),
    "11_ml_datasets": ("Данные для обучения", page_datasets),
    "12_ml_train": ("Обучение модели", page_train),
    "13_ml_models": ("Модели", page_models),
    "14_ml_metrics": ("Метрики качества", page_metrics),
    "15_reports": ("Отчёты", page_reports),
    "16_admin_dashboard": ("Администрирование", page_admin),
    "17_help": ("Справка", page_help),
    "18_feedback": ("Обратная связь", page_feedback),
    "19_feedback_list": ("Обращения (админ)", page_feedback_list),
    "20_feedback_detail": ("Карточка обращения", page_feedback_detail),
    "21_my_feedback": ("Мои обращения", page_my_feedback),
    "22_dataset_upload": ("Загрузка набора данных", page_dataset_upload),
    "23_model_upload": ("Загрузка модели", page_model_upload),
}


def build_index(items: list[tuple[str, str]]) -> str:
    cards = "\n".join(
        f'<figure class="card"><img src="svg/{slug}.svg" alt="{title}" loading="lazy">'
        f"<figcaption>{title}</figcaption></figure>"
        for slug, title in items
    )
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Прототипы страниц TextSim</title>
<style>
  body {{ font-family: Segoe UI, Arial, sans-serif; margin: 24px; background: #f8fafc; color: #1e293b; }}
  h1 {{ font-size: 22px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(420px, 1fr)); gap: 18px; }}
  .card {{ margin: 0; background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; overflow: hidden; }}
  .card img {{ display: block; width: 100%; height: auto; }}
  figcaption {{ padding: 8px 12px; font-size: 13px; color: #334155; }}
</style>
</head>
<body>
<h1>Прототипы страниц TextSim</h1>
<p>Векторные макеты (SVG) всех страниц сервиса. Используются в отчёте в разделе «Разработка интерфейса».</p>
<div class="grid">
{cards}
</div>
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    items: list[tuple[str, str]] = []
    for slug, (title, builder) in PAGES.items():
        payload = builder()
        (OUT_DIR / f"{slug}.svg").write_text(payload, encoding="utf-8")
        items.append((slug, title))
        print(f"создан {slug}.svg — {title}")

    index_path = PROJECT_ROOT / "docs" / "mockups" / "index.html"
    index_path.write_text(build_index(items), encoding="utf-8")
    print(f"индекс: {index_path}")


if __name__ == "__main__":
    main()
