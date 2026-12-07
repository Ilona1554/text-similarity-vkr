"""Скриншоты интерфейса для отчёта: движки и разрешения.

Chromium и Firefox — три разрешения, Edge и Яндекс.Браузер — desktop.

Требует запущенного сервера: python main.py runserver 127.0.0.1:8000
Запуск: python scripts/capture_screens.py
Результат: docs/screens/<движок>/<устройство>/<страница>.jpg, audit.json, index.html
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
LOGIN = "admin"
PASSWORD = "Textsim2026!"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "docs" / "screens"

DEVICES = {
    "mobile": (390, 844),
    "tablet": (768, 1024),
    "desktop": (1440, 900),
}

YANDEX = Path(r"C:\Users\amirj\AppData\Local\Yandex\YandexBrowser\Application\browser.exe")

ENGINES = {
    "chromium": {"launch": {}, "devices": ("mobile", "tablet", "desktop")},
    "firefox": {"launch": {}, "devices": ("mobile", "tablet", "desktop")},
    "edge": {"launch": {"channel": "msedge"}, "devices": ("desktop",)},
    "yandex": {"launch": {"executable_path": str(YANDEX)}, "devices": ("desktop",)},
}

PAGES = [
    ("home", "/"),
    ("documents", "/documents/"),
    ("document_upload", "/documents/upload/"),
    ("compare", "/similarity/compare/"),
    ("search", "/similarity/search/"),
    ("history", "/similarity/history/"),
    ("ml_datasets", "/ml/datasets/"),
    ("ml_train", "/ml/train/"),
    ("ml_models", "/ml/models/"),
    ("ml_metrics", "/ml/metrics/"),
    ("reports", "/reports/"),
    ("profile", "/accounts/profile/"),
    ("admin", "/admin-panel/"),
    ("help", "/help/"),
    ("feedback", "/feedback/"),
    ("feedback_list", "/admin-panel/feedback/"),
    ("feedback_detail", None),
    ("my_feedback", "/feedback/my/"),
    ("dataset_upload", "/ml/datasets/upload/"),
    ("model_upload", "/ml/models/upload/"),
]

def open_ready_result(page, prefer=("Обработка естественного языка", "Пересказ")) -> None:
    """Открыть готовый результат из истории, не создавая новую проверку."""
    target = None
    for page_number in range(1, 4):
        url = f"{BASE}/similarity/history/"
        if page_number > 1:
            url += f"?page={page_number}"
        page.goto(url, wait_until="networkidle")
        rows = page.locator("tbody tr")
        if rows.count() == 0:
            break
        for label in prefer:
            for index in range(rows.count()):
                row = rows.nth(index)
                if label in row.inner_text():
                    target = row
                    break
            if target is not None:
                break
        if target is not None or "Вперёд" not in page.content():
            break

    if target is None:
        raise RuntimeError("В истории нет подходящих проверок: сначала выполните seed_demo")

    target.locator("a", has_text="Открыть").first.click()
    page.wait_for_url("**/similarity/result/**", timeout=30000)
    page.wait_for_load_state("networkidle")


def login(page) -> None:
    page.goto(f"{BASE}/accounts/login/", wait_until="networkidle")
    page.fill("#id_username", LOGIN)
    page.fill("#id_password", PASSWORD)
    page.click("button[type=submit]")
    page.wait_for_url(f"{BASE}/", timeout=15000)


def resolve_page_url(page, name: str) -> str | None:
    """Адрес страницы с динамическим id (карточка обращения)."""
    if name != "feedback_detail":
        return None

    page.goto(f"{BASE}/admin-panel/feedback/", wait_until="networkidle")
    hrefs = page.eval_on_selector_all(
        "a[href]", "els => els.map(e => e.getAttribute('href'))"
    )
    for href in hrefs:
        if href and re.search(r"/admin-panel/feedback/\d+/$", href):
            return href.replace(BASE, "")
    return None


def capture(page, url: str, path: Path, results: list[dict], name: str, engine: str, device: str) -> None:
    page.goto(f"{BASE}{url}", wait_until="networkidle")
    path.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(path), full_page=True, type="jpeg", quality=80)

    overflow = page.evaluate(
        "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
    )
    results.append(
        {
            "engine": engine,
            "device": device,
            "page": name,
            "url": url,
            "overflow_px": int(overflow),
            "title": page.title(),
            "file": str(path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        }
    )
    status = "OK" if overflow <= 0 else f"переполнение {overflow}px"
    print(f"  {engine:9} {device:7} {name:16} {status}")


def build_index(rows: list[dict]) -> str:
    gallery = {}
    for row in rows:
        gallery.setdefault((row["engine"], row["device"]), []).append(row)

    sections = []
    for (engine, device), items in sorted(gallery.items()):
        cards = "\n".join(
            f'<figure><img src="{row["file"].replace("docs/screens/", "")}" loading="lazy" alt="{row["page"]}">'
            f'<figcaption>{row["page"]}</figcaption></figure>'
            for row in items
        )
        sections.append(
            f"<h2>{engine} · {device}</h2><div class='grid'>{cards}</div>"
        )

    return f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>Скриншоты интерфейса TextSim</title>
<style>
body {{ font-family: Segoe UI, Arial, sans-serif; margin: 24px; background: #f8fafc; color: #1e293b; }}
h1 {{ font-size: 22px; }} h2 {{ font-size: 16px; margin-top: 32px; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }}
figure {{ margin: 0; background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; overflow: hidden; }}
img {{ display: block; width: 100%; height: auto; }}
figcaption {{ padding: 6px 10px; font-size: 12px; color: #475569; }}
</style></head><body>
<h1>Скриншоты интерфейса TextSim</h1>
<p>Chromium и Firefox — три разрешения, Edge и Яндекс.Браузер — desktop.</p>
{''.join(sections)}
</body></html>"""


def main() -> None:
    results: list[dict] = []

    with sync_playwright() as playwright:
        for engine_name, config in ENGINES.items():
            engine = playwright.firefox if engine_name == "firefox" else playwright.chromium
            try:
                browser = engine.launch(**config["launch"])
            except Exception as exc:  # noqa: BLE001 - движок может быть не установлен
                print(f"  {engine_name}: не удалось запустить — {exc}")
                continue

            for device in config["devices"]:
                width, height = DEVICES[device]
                context = browser.new_context(viewport={"width": width, "height": height})
                page = context.new_page()
                login(page)

                for name, url in PAGES:
                    if url is None:
                        url = resolve_page_url(page, name)
                        if not url:
                            print(f"  {engine_name:9} {device:7} {name:16} пропуск")
                            continue
                    path = OUT_DIR / engine_name / device / f"{name}.jpg"
                    capture(page, url, path, results, name, engine_name, device)

                # Страница результата: открываем готовую проверку из истории
                open_ready_result(page)
                path = OUT_DIR / engine_name / device / "result.jpg"
                path.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(path), full_page=True, type="jpeg", quality=80)
                overflow = page.evaluate(
                    "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
                )
                results.append(
                    {
                        "engine": engine_name,
                        "device": device,
                        "page": "result",
                        "url": page.url.replace(BASE, ""),
                        "overflow_px": int(overflow),
                        "title": page.title(),
                        "file": str(path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                    }
                )
                print(f"  {engine_name:9} {device:7} {'result':16} OK")

                context.close()

            browser.close()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "audit.json").write_text(
        json.dumps({"rows": results}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / "index.html").write_text(build_index(results), encoding="utf-8")

    problems = [row for row in results if row["overflow_px"] > 0]
    print(f"\nВсего снимков: {len(results)}")
    print(f"С переполнением по ширине: {len(problems)}")
    for row in problems:
        print(f"  {row['engine']}/{row['device']}/{row['page']}: +{row['overflow_px']}px")


if __name__ == "__main__":
    main()
