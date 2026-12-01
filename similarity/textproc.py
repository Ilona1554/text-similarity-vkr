"""Базовая обработка текста: нормализация, токенизация, шинглы, разбиение.

Модуль не зависит от Django (кроме исключений) и покрывается модульными тестами.
"""
from __future__ import annotations

import hashlib
import re
from typing import Iterator

_WS_RE = re.compile(r"\s+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+")
_SENTENCE_END_RE = re.compile(r"[.!?…]+(?=\s|$)")
_WORD_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+(?:[-'][A-Za-zА-Яа-яЁё0-9]+)*")
_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)

# Частотные слова, которые не несут смысловой нагрузки при сравнении.
STOPWORDS_RU = frozenset(
    """
    а без более бы был была были было быть в вам вас весь во вот все всего всех вы
    где да даже для до его ее если есть еще же за здесь и из или им их к как ко когда
    кто ли либо мне может мы на надо наш не него нее нет ни них но ну о об однако он
    она они оно от очень по под при с со так также такой там те тем то того тоже той
    только том ты у уже хотя чего чей чем что чтобы чья эта эти это этого этой этом
    этот я
    """.split()
)

STOPWORDS_EN = frozenset(
    """
    a an and are as at be been but by can could did do does for from had has have he her
    his how i if in into is it its may me might more most must my no not of on or our
    shall she should so some such than that the their them then there these they this
    those to was we were what when where which who will with would you your
    """.split()
)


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


def significant_tokens(text: str, *, min_length: int = 3) -> list[str]:
    """Токены без стоп-слов и слишком коротких слов — для сравнения по смыслу."""
    stopwords = STOPWORDS_RU | STOPWORDS_EN
    tokens = tokenize(text)
    return [token for token in tokens if len(token) >= min_length and token not in stopwords]


def split_sentences(text: str) -> list[str]:
    """Разбить текст на предложения по знакам конца предложения."""
    return [sentence for _, _, sentence in iter_sentence_spans(text)]


def iter_sentence_spans(text: str) -> Iterator[tuple[int, int, str]]:
    """Итератор предложений с позициями в исходном тексте.

    Позиции нужны для подсветки совпавших фрагментов.
    """
    raw = text or ""
    start = 0
    for match in _SENTENCE_END_RE.finditer(raw):
        end = match.end()
        piece = raw[start:end].strip()
        if piece:
            offset = raw.index(piece, start)
            yield offset, offset + len(piece), piece
        start = end
    tail = raw[start:].strip()
    if tail:
        offset = raw.index(tail, start) if tail in raw[start:] else start
        yield offset, offset + len(tail), tail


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


def char_shingles(text: str, n: int = 5) -> set[str]:
    """Символьные n-граммы по нормализованному тексту (устойчивы к опечаткам)."""
    if n <= 0:
        raise ValueError("Размер шингла должен быть положительным")
    normalized = normalize_text(text).replace(" ", "")
    if len(normalized) < n:
        return {normalized} if normalized else set()
    return {normalized[i : i + n] for i in range(len(normalized) - n + 1)}


def split_into_chunks(
    text: str,
    *,
    max_chars: int = 1000,
    min_chars: int = 200,
) -> list[dict]:
    """Сгруппировать предложения во фрагменты для поиска совпадений.

    Возвращает список словарей: text, char_start, char_end.
    """
    if max_chars <= 0:
        raise ValueError("max_chars должен быть положительным")

    chunks: list[dict] = []
    buffer_start: int | None = None
    buffer_end = 0
    buffer_parts: list[str] = []

    def flush() -> None:
        nonlocal buffer_start, buffer_end, buffer_parts
        if buffer_parts and buffer_start is not None:
            chunks.append(
                {
                    "text": " ".join(buffer_parts).strip(),
                    "char_start": buffer_start,
                    "char_end": buffer_end,
                }
            )
        buffer_start, buffer_end, buffer_parts = None, 0, []

    for start, end, sentence in iter_sentence_spans(text):
        if buffer_start is None:
            buffer_start = start
        candidate_length = (end - buffer_start) if buffer_parts else len(sentence)
        if buffer_parts and candidate_length > max_chars:
            flush()
            buffer_start = start
        buffer_parts.append(sentence)
        buffer_end = end

        if buffer_end - buffer_start >= max_chars:
            flush()

    flush()

    # Мелкие хвосты присоединяем к предыдущему фрагменту.
    if len(chunks) > 1 and len(chunks[-1]["text"]) < min_chars:
        tail = chunks.pop()
        chunks[-1]["text"] = f"{chunks[-1]['text']} {tail['text']}".strip()
        chunks[-1]["char_end"] = tail["char_end"]

    return chunks
