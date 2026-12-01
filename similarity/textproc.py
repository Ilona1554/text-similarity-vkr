"""Базовая обработка текста: нормализация, токенизация, статистика, шинглы.

Модуль не зависит от Django и покрывается модульными тестами.
"""
from __future__ import annotations

import hashlib
import re

_WS_RE = re.compile(r"\s+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+")
_WORD_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+(?:[-'][A-Za-zА-Яа-яЁё0-9]+)*")
_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)


def normalize_whitespace(text: str) -> str:
    """Схлопнуть пробельные символы и обрезать края."""
    return _WS_RE.sub(" ", (text or "").replace("\u00a0", " ")).strip()


def normalize_text(text: str, *, lowercase: bool = True) -> str:
    """Привести текст к сравнимому виду: ё→е, без пунктуации, один пробел."""
    text = normalize_whitespace(text).replace("ё", "е").replace("Ё", "Е")
    text = _PUNCT_RE.sub(" ", text)
    text = normalize_whitespace(text)
    return text.lower() if lowercase else text


def tokenize(text: str) -> list[str]:
    """Выделить слова и числа в нижнем регистре."""
    return [match.group(0).lower() for match in _WORD_RE.finditer(text or "")]


def split_sentences(text: str) -> list[str]:
    """Разбить текст на предложения по знакам конца предложения."""
    prepared = normalize_whitespace(text)
    if not prepared:
        return []
    return [part.strip() for part in _SENTENCE_SPLIT_RE.split(prepared) if part.strip()]


def count_stats(text: str) -> dict[str, int]:
    """Посчитать символы, слова и предложения."""
    raw = text or ""
    return {
        "chars": len(raw),
        "words": len(tokenize(raw)),
        "sentences": len(split_sentences(raw)),
    }


def content_hash(text: str) -> str:
    """SHA-256 от нормализованного текста — для поиска дублей."""
    normalized = normalize_text(text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def shingles(tokens: list[str], n: int = 3) -> set[tuple[str, ...]]:
    """Множество n-грамм (шинглов) по последовательности токенов."""
    if n <= 0:
        raise ValueError("Размер шингла должен быть положительным")
    if len(tokens) < n:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}
