"""Тесты поиска и подсветки совпавших фрагментов."""
from __future__ import annotations

from similarity.matching import (
    find_matching_fragments,
    highlight_html,
    merge_spans,
    tokenize_with_spans,
)

PARAGRAPH = (
    "Система выполняет сравнение текстовых документов и определяет наличие заимствований. "
    "Для каждого документа рассчитываются метрики схожести и формируется отчёт."
)
OTHER = (
    "В отчёте приводятся результаты проверки, перечень совпавших фрагментов "
    "и рекомендации для эксперта."
)


def test_tokenize_with_spans_returns_positions():
    text = "Первое слово, второе."
    tokens = tokenize_with_spans(text)

    assert [token.text for token in tokens] == ["первое", "слово", "второе"]
    for token in tokens:
        assert text[token.start:token.end].lower() == token.text


def test_fragments_found_for_identical_texts():
    fragments = find_matching_fragments(PARAGRAPH, PARAGRAPH)
    assert fragments
    first = fragments[0]
    assert first["tokens"] >= 6
    assert 0 <= first["left_start"] < first["left_end"] <= len(PARAGRAPH)
    assert 0 <= first["right_start"] < first["right_end"] <= len(PARAGRAPH)
    assert first["similarity"] > 0.9


def test_fragments_found_for_partially_shared_text():
    left = PARAGRAPH + " " + OTHER
    right = "Вводный абзац. " + PARAGRAPH
    fragments = find_matching_fragments(left, right)

    assert fragments
    assert any("сравнение текстовых документов" in fragment["text"] for fragment in fragments)


def test_no_fragments_for_unrelated_texts():
    assert find_matching_fragments(PARAGRAPH, OTHER) == []


def test_empty_texts_return_no_fragments():
    assert find_matching_fragments("", PARAGRAPH) == []


def test_merge_spans_joins_overlaps():
    assert merge_spans([(0, 5), (3, 9), (12, 15)]) == [(0, 9), (12, 15)]


def test_highlight_html_escapes_and_marks():
    html = highlight_html("Опасно <script> и текст", [(7, 15)])
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "<mark>&lt;script&gt;</mark>" in html


def test_highlight_html_without_spans_escapes_only():
    assert highlight_html("<b>", []) == "&lt;b&gt;"
