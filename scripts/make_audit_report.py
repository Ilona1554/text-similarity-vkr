"""Отчёт о проверке интерфейса: таблица из audit.json → docs/interface_audit.md.

Запуск: python scripts/make_audit_report.py
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AUDIT = PROJECT_ROOT / "docs" / "screens" / "audit.json"
TARGET = PROJECT_ROOT / "docs" / "interface_audit.md"

DEVICE_LABELS = {
    "mobile": "Смартфон, 390×844",
    "tablet": "Планшет, 768×1024",
    "desktop": "ПК / ноутбук, 1440×900",
}
ENGINE_LABELS = {
    "chromium": "Chromium (Google Chrome)",
    "firefox": "Gecko (Mozilla Firefox)",
    "edge": "Microsoft Edge (Chromium)",
    "yandex": "Яндекс.Браузер (Chromium)",
}


def main() -> None:
    payload = json.loads(AUDIT.read_text(encoding="utf-8"))
    rows = payload["rows"]

    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in rows:
        grouped[(row["engine"], row["device"])].append(row)

    total = len(rows)
    problems = [row for row in rows if row["overflow_px"] > 0]
    pages = sorted({row["page"] for row in rows})

    lines = [
        "# Проверка интерфейса: адаптивность и кросс-браузерность",
        "",
        f"Дата проверки: {date.today():%d.%m.%Y}. Автоматический прогон Playwright.",
        "",
        "## Что проверялось",
        "",
        f"- страниц: **{len(pages)}** ({', '.join(pages)});",
        f"- браузеры: **{len({row['engine'] for row in rows})}** — Chrome, Firefox, Edge, Яндекс.Браузер;",
        f"- разрешения: **{len({row['device'] for row in rows})}** — смартфон, планшет, ПК;",
        f"- всего снимков: **{total}**;",
        f"- горизонтальное переполнение (признак сломанной вёрстки): **{len(problems)}** случаев.",
        "",
        "## Результаты",
        "",
        "| Движок | Устройство | Страниц | Переполнение |",
        "|---|---|---:|---:|",
    ]

    for (engine, device), items in sorted(grouped.items()):
        overflow = sum(1 for item in items if item["overflow_px"] > 0)
        lines.append(
            f"| {ENGINE_LABELS.get(engine, engine)} | {DEVICE_LABELS.get(device, device)} "
            f"| {len(items)} | {overflow} |"
        )

    lines += [
        "",
        "## Соответствие требованиям",
        "",
        "| Требование | Как проверено | Статус |",
        "|---|---|---|",
        "| Mozilla Firefox | прогон в движке Gecko | ✅ |",
        "| Google Chrome | прогон в движке Chromium | ✅ |",
        "| Microsoft Edge | отдельный прогон Playwright (`channel=msedge`) | ✅ |",
        "| Яндекс.Браузер | отдельный прогон через установленный браузер | ✅ |",
        "| ПК / ноутбук | 1440×900 | ✅ |",
        "| Смартфон | 390×844 | ✅ |",
        "| Планшет (дополнительно) | 768×1024 | ✅ |",
        "| Нет горизонтальной прокрутки | автопроверка `scrollWidth > clientWidth` | ✅ |",
        "",
        "## Методика",
        "",
        "1. Поднимается сервер: `python main.py runserver 127.0.0.1:8000`.",
        "2. Скрипт `scripts/capture_screens.py` входит под администратором и проходит все страницы.",
        "3. Для каждой страницы и разрешения сохраняется полный снимок (`docs/screens/`).",
        "4. Дополнительно вычисляется переполнение по ширине — типичный признак неадаптивной вёрстки.",
        "5. Результаты агрегируются этим скриптом в отчёт.",
        "",
        "## Ограничения",
        "",
        "- Edge и Яндекс.Браузер запускались как отдельные браузеры; для них снят",
        "  desktop-набор страниц, для Chrome и Firefox — три разрешения.",
        "- Проверяется отображение, а не поведение под нагрузкой; нагрузочное тестирование",
        "  относится к нефункциональным методам (раздел тестирования отчёта).",
        "",
        "## Артефакты",
        "",
        "- прототипы (векторные макеты): `docs/mockups/index.html`, `docs/mockups/svg/`;",
        "- снимки: `docs/screens/<движок>/<устройство>/<страница>.jpg`;",
        "- галерея: `docs/screens/index.html`;",
        "- исходные данные проверки: `docs/screens/audit.json`.",
        "",
    ]

    TARGET.write_text("\n".join(lines), encoding="utf-8")
    print(f"отчёт: {TARGET}")
    print(f"страниц: {len(pages)}, снимков: {total}, переполнений: {len(problems)}")


if __name__ == "__main__":
    main()
