"""Снимки развёрнутого сайта на Render (для отчёта и README).

Запуск: python scripts/capture_live.py
Результат: docs/screens/live/<страница>.jpg
"""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "https://textsim-i4qg.onrender.com"
LOGIN = "admin"
PASSWORD = "Textsim2026!"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "docs" / "screens" / "live"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})

        def shot(name: str) -> None:
            page.wait_for_timeout(600)
            page.screenshot(path=OUT_DIR / f"{name}.jpg", type="jpeg", quality=82)
            saved.append(name)

        page.goto(f"{BASE}/", wait_until="networkidle", timeout=180000)
        shot("home")

        page.goto(f"{BASE}/accounts/login/", wait_until="networkidle", timeout=120000)
        shot("login")

        page.fill("input[name=username]", LOGIN)
        page.fill("input[name=password]", PASSWORD)
        page.click("button[type=submit]")
        page.wait_for_load_state("networkidle", timeout=180000)

        page.goto(f"{BASE}/similarity/history/", wait_until="networkidle", timeout=120000)
        rows = page.locator("tbody tr")
        target = None
        for page_number in range(1, 4):
            url = f"{BASE}/similarity/history/"
            if page_number > 1:
                url += f"?page={page_number}"
            page.goto(url, wait_until="networkidle", timeout=120000)
            rows = page.locator("tbody tr")
            if rows.count() == 0:
                break
            for label in ("Совпадение", "Пересказ"):
                for index in range(rows.count()):
                    row = rows.nth(index)
                    if label in row.inner_text():
                        target = row
                        break
                if target is not None:
                    break
            if target is not None:
                break
        if target is None:
            raise RuntimeError("В истории нет подходящих проверок: сначала выполните seed_demo")
        target.locator("a", has_text="Открыть").first.click()
        page.wait_for_url("**/similarity/result/**", timeout=120000)
        page.wait_for_load_state("networkidle", timeout=180000)
        shot("compare_result")

        page.goto(f"{BASE}/documents/", wait_until="networkidle", timeout=120000)
        shot("documents")

        page.goto(f"{BASE}/ml/models/", wait_until="networkidle", timeout=120000)
        shot("ml_models")

        page.goto(f"{BASE}/ml/datasets/", wait_until="networkidle", timeout=120000)
        shot("ml_datasets")

        page.goto(f"{BASE}/reports/", wait_until="networkidle", timeout=120000)
        shot("reports")

        browser.close()

    print("сервер:", BASE)
    print("снимков:", len(saved))
    for name in saved:
        print("  ", name)


if __name__ == "__main__":
    main()
