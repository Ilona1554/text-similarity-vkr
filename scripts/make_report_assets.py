"""Сборка графических материалов для отчёта.

- растровые версии SVG-макетов и диаграмм;
- коллажи «четыре браузера» и «три устройства»;
- сетка макетов страниц.
Запуск: python scripts/make_report_assets.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS = PROJECT_ROOT / "docs" / "report" / "assets"
DIAGRAMS = PROJECT_ROOT / "docs" / "report" / "diagrams"
TMP = PROJECT_ROOT / "docs" / "report" / "_render"

sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
from make_wireframes import PAGES as WIREFRAMES  # noqa: E402

FONT_PATH = Path(r"C:\Windows\Fonts\arial.ttf")
FONT_BOLD = Path(r"C:\Windows\Fonts\arialbd.ttf")


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold and FONT_BOLD.exists() else FONT_PATH
    return ImageFont.truetype(str(path), size)


def render_svg(page, svg_path: Path, out_path: Path, scale: float = 1.0) -> tuple[int, int]:
    text = svg_path.read_text(encoding="utf-8")
    width = int(re.search(r'width="(\d+)"', text).group(1))
    height = int(re.search(r'height="(\d+)"', text).group(1))
    page.set_viewport_size({"width": width, "height": height})
    page.set_content(text, wait_until="load")
    page.wait_for_timeout(150)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(
        path=str(out_path),
        clip={"x": 0, "y": 0, "width": width, "height": height},
        timeout=60000,
    )
    if scale != 1.0:
        image = Image.open(out_path)
        image = image.resize((int(image.width * scale), int(image.height * scale)))
        image.save(out_path, quality=92)
    return width, height


def label(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, size: int = 28, bold: bool = True) -> None:
    draw.text((x, y), text, font=font(size, bold), fill="#1e293b")


def compose_mockups(rendered: list[tuple[str, Path]]) -> None:
    columns = 4
    thumb_w, thumb_h = 620, 416
    pad, label_h = 26, 40
    rows = (len(rendered) + columns - 1) // columns
    width = columns * thumb_w + (columns + 1) * pad
    height = rows * (thumb_h + label_h) + (rows + 1) * pad
    canvas = Image.new("RGB", (width, height), "#f8fafc")
    draw = ImageDraw.Draw(canvas)
    for index, (title, path) in enumerate(rendered):
        row, col = divmod(index, columns)
        x = pad + col * (thumb_w + pad)
        y = pad + row * (thumb_h + label_h + pad)
        image = Image.open(path).convert("RGB").resize((thumb_w, thumb_h))
        canvas.paste(image, (x, y))
        draw.rectangle([x, y, x + thumb_w, y + thumb_h], outline="#94a3b8", width=2)
        label(draw, x, y + thumb_h + 8, title, size=22, bold=False)
    canvas.save(ASSETS / "mockups_grid.png", quality=90)
    print("mockups_grid.png", canvas.size)


def compose_browsers() -> None:
    engines = [("Chromium (Chrome)", "chromium"), ("Firefox", "firefox"), ("Microsoft Edge", "edge"), ("Яндекс.Браузер", "yandex")]
    cell_w, cell_h = 760, 475
    pad, label_h = 24, 40
    width = 2 * cell_w + 3 * pad
    height = 2 * (cell_h + label_h) + 3 * pad
    canvas = Image.new("RGB", (width, height), "#f8fafc")
    draw = ImageDraw.Draw(canvas)
    for index, (title, engine) in enumerate(engines):
        row, col = divmod(index, 2)
        x = pad + col * (cell_w + pad)
        y = pad + row * (cell_h + label_h + pad)
        image = Image.open(PROJECT_ROOT / "docs" / "screens" / engine / "desktop" / "home.jpg")
        image = image.convert("RGB").resize((cell_w, cell_h))
        canvas.paste(image, (x, y))
        draw.rectangle([x, y, x + cell_w, y + cell_h], outline="#94a3b8", width=2)
        label(draw, x, y + cell_h + 6, title, size=24)
    canvas.save(ASSETS / "browsers.png", quality=90)
    print("browsers.png", canvas.size)


def compose_devices() -> None:
    items = [("Смартфон (390)", "mobile"), ("Планшет (768)", "tablet"), ("Ноутбук (1440)", "desktop")]
    target_h = 620
    images = []
    for title, device in items:
        image = Image.open(PROJECT_ROOT / "docs" / "screens" / "chromium" / device / "home.jpg").convert("RGB")
        ratio = target_h / image.height
        images.append((title, image.resize((int(image.width * ratio), target_h))))
    pad, label_h = 24, 40
    width = sum(image.width for _, image in images) + (len(images) + 1) * pad
    height = target_h + label_h + 2 * pad
    canvas = Image.new("RGB", (width, height), "#f8fafc")
    draw = ImageDraw.Draw(canvas)
    x = pad
    for title, image in images:
        canvas.paste(image, (x, pad))
        draw.rectangle([x, pad, x + image.width, pad + image.height], outline="#94a3b8", width=2)
        label(draw, x, pad + image.height + 6, title, size=17)
        x += image.width + pad
    canvas.save(ASSETS / "devices.png", quality=90)
    print("devices.png", canvas.size)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(device_scale_factor=1)

        rendered = []
        for slug, (title, _builder) in WIREFRAMES.items():
            svg = PROJECT_ROOT / "docs" / "mockups" / "svg" / f"{slug}.svg"
            png = TMP / f"{slug}.png"
            render_svg(page, svg, png, scale=1.0)
            rendered.append((title, png))
            print("макет:", slug)

        integration = DIAGRAMS / "integration_sequence.svg"
        if integration.exists():
            render_svg(page, integration, DIAGRAMS / "integration_sequence.png", scale=1.0)
            print("диаграмма интеграции")

        browser.close()

    compose_mockups(rendered)
    compose_browsers()
    compose_devices()


if __name__ == "__main__":
    main()
