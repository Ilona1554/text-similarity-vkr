"""Тесты базовой обработки текста."""
import pytest

from similarity.textproc import (
    content_hash,
    count_stats,
    normalize_text,
    normalize_whitespace,
    shingles,
    split_sentences,
    tokenize,
)


def test_normalize_whitespace_collapses_spaces_and_nbsp():
    assert normalize_whitespace("  текст\u00a0 \n с   пробелами  ") == "текст с пробелами"


def test_normalize_text_lowercases_removes_punctuation_and_yo():
    result = normalize_text("Ёлка, СТОИТ! В лесу?")
    assert result == "елка стоит в лесу"


def test_tokenize_keeps_hyphenated_and_numeric_tokens():
    tokens = tokenize("TF-IDF модель 2026 года")
    assert tokens == ["tf-idf", "модель", "2026", "года"]


def test_split_sentences_returns_sentences():
    sentences = split_sentences("Первое предложение. Второе! Третье?")
    assert sentences == ["Первое предложение.", "Второе!", "Третье?"]


def test_split_sentences_empty_text():
    assert split_sentences("   ") == []


def test_count_stats_counts_chars_words_sentences():
    stats = count_stats("Привет, мир. Это тест.")
    assert stats["chars"] == len("Привет, мир. Это тест.")
    assert stats["words"] == 4
    assert stats["sentences"] == 2


def test_content_hash_is_stable_for_normalized_text():
    assert content_hash("Привет, мир!") == content_hash("привет мир")


def test_content_hash_differs_for_different_texts():
    assert content_hash("первый текст") != content_hash("второй текст")


def test_shingles_returns_unique_ngrams():
    result = shingles(["a", "b", "c", "d"], n=3)
    assert result == {("a", "b", "c"), ("b", "c", "d")}


def test_shingles_handles_short_input():
    assert shingles(["a", "b"], n=3) == {("a", "b")}


def test_shingles_rejects_non_positive_n():
    with pytest.raises(ValueError):
        shingles(["a", "b", "c"], n=0)
