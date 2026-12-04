"""Поиск и подсветка совпавших фрагментов двух текстов.

Алгоритм: токенизация с позициями → поиск общих блоков через SequenceMatcher →
объединение соседних блоков → перевод токенных индексов в символьные позиции.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from html import escape

_TOKEN_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+(?:[-'][A-Za-zА-Яа-яЁё0-9]+)*")

MIN_TOKENS = 6
GAP_TOKENS = 2
MAX_FRAGMENTS = 20

# SequenceMatcher по токенам тоже квадратичный: на очень больших документах
# поиск фрагментов ограничивается началом текста.
MAX_TOKENS_FOR_MATCH = 8_000


@dataclass(frozen=True)
class Token:
    text: str
    start: int
    end: int


def tokenize_with_spans(text: str) -> list[Token]:
    """Токены с позициями в исходном тексте."""
    return [
        Token(match.group(0).lower(), match.start(), match.end())
        for match in _TOKEN_RE.finditer(text or "")
    ]


@dataclass
class _Block:
    a: int
    b: int
    size: int


def _merge_blocks(blocks: list[_Block]) -> list[_Block]:
    """Объединить блоки, разделённые одним-двумя токенами."""
    merged: list[_Block] = []
    for block in blocks:
        if merged:
            last = merged[-1]
            gap_left = block.a - (last.a + last.size)
            gap_right = block.b - (last.b + last.size)
            if 0 <= gap_left <= GAP_TOKENS and 0 <= gap_right <= GAP_TOKENS:
                merged[-1] = _Block(last.a, last.b, block.a + block.size - last.a)
                continue
        merged.append(_Block(block.a, block.b, block.size))
    return merged


def find_matching_fragments(
    left: str,
    right: str,
    *,
    min_tokens: int = MIN_TOKENS,
    max_fragments: int = MAX_FRAGMENTS,
) -> list[dict]:
    """Найти общие фрагменты и вернуть их с символьными позициями и схожестью."""
    left_tokens = tokenize_with_spans(left)[:MAX_TOKENS_FOR_MATCH]
    right_tokens = tokenize_with_spans(right)[:MAX_TOKENS_FOR_MATCH]
    if not left_tokens or not right_tokens:
        return []

    matcher = SequenceMatcher(
        None,
        [token.text for token in left_tokens],
        [token.text for token in right_tokens],
        autojunk=False,
    )
    blocks = [_Block(a, b, size) for a, b, size in matcher.get_matching_blocks() if size >= min_tokens]
    if not blocks:
        return []

    fragments: list[dict] = []
    for block in _merge_blocks(blocks)[:max_fragments]:
        left_start = left_tokens[block.a].start
        left_end = left_tokens[block.a + block.size - 1].end
        right_start = right_tokens[block.b].start
        right_end = right_tokens[block.b + block.size - 1].end

        fragment_left = left[left_start:left_end]
        fragment_right = right[right_start:right_end]

        fragments.append(
            {
                "left_start": left_start,
                "left_end": left_end,
                "right_start": right_start,
                "right_end": right_end,
                "tokens": block.size,
                "similarity": _fragment_similarity(fragment_left, fragment_right),
                "text": fragment_left,
                "matched_text": fragment_right,
            }
        )

    fragments.sort(key=lambda item: (item["tokens"], item["similarity"]), reverse=True)
    return fragments


def _fragment_similarity(left: str, right: str) -> float:
    """Схожесть двух фрагментов по символьным шинглам."""
    from similarity.textproc import char_shingles

    first, second = char_shingles(left), char_shingles(right)
    union = first | second
    if not union:
        return 0.0
    return round(len(first & second) / len(union), 4)


def merge_spans(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Объединить пересекающиеся интервалы."""
    ordered = sorted((start, end) for start, end in spans if end > start)
    merged: list[tuple[int, int]] = []
    for start, end in ordered:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def highlight_html(text: str, spans: list[tuple[int, int]]) -> str:
    """Экранировать текст и обернуть совпавшие интервалы в <mark>."""
    merged = merge_spans(spans)
    pieces: list[str] = []
    position = 0
    for start, end in merged:
        start = max(start, position)
        if end <= start:
            continue
        pieces.append(escape(text[position:start]))
        pieces.append(f"<mark>{escape(text[start:end])}</mark>")
        position = end
    pieces.append(escape(text[position:]))
    return "".join(pieces)
