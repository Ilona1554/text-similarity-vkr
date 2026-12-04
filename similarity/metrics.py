"""Метрики схожести текстов.

Реализованы независимые меры, которые затем объединяются в итоговый вердикт:
косинус TF-IDF (словесный и символьный), Jaccard и Dice по шинглам,
вложенность (containment), нормированное расстояние Левенштейна,
SequenceMatcher и BM25 для ранжирования корпуса.
"""
from __future__ import annotations

import math
from collections import Counter

from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity as sklearn_cosine

from similarity.textproc import normalize_text, tokenize

DEFAULT_SHINGLE_SIZE = 3

# Ограничения для квадратичных метрик: на длинных текстах они растут как O(n²).
# Косинус, шинглы и пересечение токенов считаются по всему тексту — они линейны.
SEQUENCE_LIMIT = 5_000
LEVENSHTEIN_LIMIT = 20_000


def _words(text: str) -> list[str]:
    """Нормализованные токены для сравнения."""
    return tokenize(normalize_text(text))


def cosine_tfidf(
    left: str,
    right: str,
    *,
    analyzer: str = "word",
    ngram_range: tuple[int, int] = (1, 2),
) -> float:
    """Косинусная мера между TF-IDF векторами двух текстов.

    analyzer='word' — слова и словосочетания, 'char_wb' — символьные n-граммы
    (устойчивы к опечаткам и словоформам).
    """
    prepared = [normalize_text(left), normalize_text(right)]
    if not any(prepared):
        return 0.0
    try:
        matrix = TfidfVectorizer(
            analyzer=analyzer,
            ngram_range=ngram_range,
            sublinear_tf=True,
            min_df=1,
        ).fit_transform(prepared)
    except ValueError:  # пустой словарь (например, только пунктуация)
        return 0.0

    if matrix.shape[1] == 0:
        return 0.0
    return float(sklearn_cosine(matrix[0], matrix[1])[0][0])


def cosine_combined(left: str, right: str) -> dict[str, float]:
    """Косинус по словам, по символам и их среднее."""
    word = cosine_tfidf(left, right, analyzer="word", ngram_range=(1, 2))
    char = cosine_tfidf(left, right, analyzer="char_wb", ngram_range=(3, 5))
    return {
        "cosine_word": round(word, 4),
        "cosine_char": round(char, 4),
        "cosine": round((word + char) / 2, 4),
    }


def _shingle_sets(left: str, right: str, size: int) -> tuple[set, set]:
    from similarity.textproc import shingles

    return shingles(_words(left), size), shingles(_words(right), size)


def jaccard(left: str, right: str, *, size: int = DEFAULT_SHINGLE_SIZE) -> float:
    """Мера Jaccard: доля общих шинглов от объединения."""
    first, second = _shingle_sets(left, right, size)
    union = first | second
    if not union:
        return 0.0
    return round(len(first & second) / len(union), 4)


def dice(left: str, right: str, *, size: int = DEFAULT_SHINGLE_SIZE) -> float:
    """Коэффициент Дайса: 2·|A∩B| / (|A| + |B|)."""
    first, second = _shingle_sets(left, right, size)
    total = len(first) + len(second)
    if not total:
        return 0.0
    return round(2 * len(first & second) / total, 4)


def containment(source: str, target: str, *, size: int = DEFAULT_SHINGLE_SIZE) -> float:
    """Какая доля шинглов source присутствует в target (направленная мера)."""
    first, second = _shingle_sets(source, target, size)
    if not first:
        return 0.0
    return round(len(first & second) / len(first), 4)


def containment_max(left: str, right: str, *, size: int = DEFAULT_SHINGLE_SIZE) -> float:
    """Максимум из двух направлений вложенности."""
    return max(containment(left, right, size=size), containment(right, left, size=size))


def levenshtein_ratio(left: str, right: str) -> float:
    """Нормированная схожесть по Левенштейну (0…1), rapidfuzz.

    Для текстов длиннее LEVENSHTEIN_LIMIT сравнивается начало строки:
    полное расстояние на сотнях тысяч символов неприемлемо по времени.
    """
    first = normalize_text(left)[:LEVENSHTEIN_LIMIT]
    second = normalize_text(right)[:LEVENSHTEIN_LIMIT]
    if not first and not second:
        return 0.0
    return round(fuzz.ratio(first, second) / 100, 4)


def sequence_ratio(left: str, right: str) -> float:
    """Коэффициент SequenceMatcher (Ratcliff/Obershelp) по нормализованному тексту.

    Алгоритм квадратичный, поэтому на длинных текстах используется префикс
    длиной SEQUENCE_LIMIT символов (ограничение зафиксировано в отчёте).
    """
    from difflib import SequenceMatcher

    first = normalize_text(left)[:SEQUENCE_LIMIT]
    second = normalize_text(right)[:SEQUENCE_LIMIT]
    if not first and not second:
        return 0.0
    return round(SequenceMatcher(None, first, second, autojunk=False).ratio(), 4)


def token_overlap(left: str, right: str) -> float:
    """Доля общих значимых токенов от меньшего множества."""
    first, second = set(_words(left)), set(_words(right))
    if not first or not second:
        return 0.0
    return round(len(first & second) / min(len(first), len(second)), 4)


def bm25_scores(
    query: str,
    documents: list[str],
    *,
    k1: float = 1.5,
    b: float = 0.75,
) -> list[float]:
    """Оценки BM25 для набора документов относительно запроса."""
    query_tokens = _words(query)
    tokenized = [_words(document) for document in documents]
    if not query_tokens or not tokenized:
        return [0.0] * len(documents)

    total = len(tokenized)
    average_length = sum(len(tokens) for tokens in tokenized) / total or 1.0

    document_frequency: Counter[str] = Counter()
    for tokens in tokenized:
        document_frequency.update(set(tokens))

    idf = {
        term: math.log(1 + (total - document_frequency[term] + 0.5) / (document_frequency[term] + 0.5))
        for term in set(query_tokens)
    }

    scores: list[float] = []
    for tokens in tokenized:
        frequencies = Counter(tokens)
        length = len(tokens) or 1
        score = 0.0
        for term in query_tokens:
            if term not in frequencies:
                continue
            frequency = frequencies[term]
            score += idf[term] * (
                frequency * (k1 + 1) / (frequency + k1 * (1 - b + b * length / average_length))
            )
        scores.append(round(score, 4))
    return scores


def normalized_scores(scores: list[float]) -> list[float]:
    """Привести оценки BM25 к диапазону 0…1 для отображения."""
    if not scores:
        return []
    maximum = max(scores)
    if maximum <= 0:
        return [0.0] * len(scores)
    return [round(score / maximum, 4) for score in scores]
