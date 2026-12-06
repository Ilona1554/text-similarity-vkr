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

LEFT_TEXT = (
    "Центральный банк Российской Федерации повысил ключевую ставку до 16 процентов годовых. "
    "Решение принято на заседании совета директоров и вступает в силу с понедельника."
)
RIGHT_TEXT = (
    "ЦБ РФ поднял ключевую ставку до 16% годовых. Совет директоров принял такое решение, "
    "оно начнёт действовать с понедельника."
)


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

        page.goto(f"{BASE}/similarity/compare/", wait_until="networkidle", timeout=120000)
        page.fill("#id_left_text", LEFT_TEXT)
        page.fill("#id_right_text", RIGHT_TEXT)
        # именно кнопка формы сравнения, а не «Выйти» в навигации
        page.click("button.btn-primary[type=submit]")
        page.wait_for_url("**/similarity/result/**", timeout=240000)
        page.wait_for_load_state("networkidle", timeout=180000)
        shot("compare_result")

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
