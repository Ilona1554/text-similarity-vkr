"""Подсчёт логических строк кода (для приложения к отчёту по практике).

Считаются непустые строки, не являющиеся комментариями.
Отдельно считаются Python-код и разметка (html/css/js) — требования
к сетевому ресурсу и к интеллектуальному сервису считают их по-разному.

Запуск: python scripts/count_loc.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {
    ".venv", "venv", "__pycache__", "migrations", "staticfiles", "media",
    ".git", ".pytest_cache", "node_modules", ".idea", ".vscode",
}

PY_EXT = {".py"}
MARKUP_EXT = {".html", ".css", ".js"}


def iter_files(extensions: set[str]):
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in extensions:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        yield path


def count_logical_lines(path: Path) -> int:
    total = 0
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return 0
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("//"):
            continue
        total += 1
    return total


def summarize(extensions: set[str]) -> tuple[int, list[tuple[Path, int]]]:
    rows = []
    for path in iter_files(extensions):
        lines = count_logical_lines(path)
        if lines:
            rows.append((path.relative_to(ROOT), lines))
    rows.sort(key=lambda item: item[1], reverse=True)
    return sum(lines for _, lines in rows), rows


def main() -> int:
    py_total, py_rows = summarize(PY_EXT)
    markup_total, markup_rows = summarize(MARKUP_EXT)

    print("Python (алгоритмический код):")
    for path, lines in py_rows:
        print(f"  {lines:5}  {path}")
    print(f"  {'-' * 40}")
    print(f"  {py_total:5}  ИТОГО Python\n")

    print("Разметка и клиентские скрипты:")
    for path, lines in markup_rows:
        print(f"  {lines:5}  {path}")
    print(f"  {'-' * 40}")
    print(f"  {markup_total:5}  ИТОГО разметка\n")

    print(f"Всего (Python + разметка): {py_total + markup_total}")
    print(f"Требование: Python >= 2000, разметка входит в счёт для сетевого ресурса.")
    return 0 if py_total + markup_total else 1


if __name__ == "__main__":
    sys.exit(main())
