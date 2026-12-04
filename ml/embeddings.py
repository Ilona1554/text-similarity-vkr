"""Семантические эмбеддинги предложений (DL-часть).

Используется предобученный трансформер `cointegrated/rubert-tiny2`:
он компактный (~29 млн параметров), работает на CPU и хорошо подходит для русского языка.
Векторы нормализуются, поэтому скалярное произведение равно косинусной близости.

Веса модели не хранятся в репозитории: они скачиваются один раз и кэшируются
библиотекой Hugging Face. В `metrics.json` фиксируется имя и версия модели.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = PROJECT_ROOT / "data" / "embeddings"

MODEL_NAME = "cointegrated/rubert-tiny2"
EMBEDDING_DIM = 312
BATCH_SIZE = 128


@lru_cache(maxsize=2)
def get_encoder(model_name: str = MODEL_NAME):
    """Загрузить модель один раз за процесс."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


def encode(texts: list[str], *, model_name: str = MODEL_NAME) -> np.ndarray:
    """Нормализованные эмбеддинги текстов."""
    if not texts:
        return np.empty((0, EMBEDDING_DIM), dtype=np.float32)

    model = get_encoder(model_name)
    vectors = model.encode(
        [text or "" for text in texts],
        batch_size=BATCH_SIZE,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return np.asarray(vectors, dtype=np.float32)


def cosine_rows(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    """Косинусная близость построчно (векторы уже нормализованы)."""
    if left.shape != right.shape:
        raise ValueError("Размерности эмбеддингов не совпадают")
    return np.sum(left * right, axis=1)


def pair_cosine(
    left_texts: list[str], right_texts: list[str], *, model_name: str = MODEL_NAME
) -> np.ndarray:
    """Косинус между эмбеддингами пар текстов."""
    if len(left_texts) != len(right_texts):
        raise ValueError("Количество левых и правых текстов не совпадает")
    return cosine_rows(encode(left_texts, model_name=model_name), encode(right_texts, model_name=model_name))


def split_cosine(split, *, cache_key: str, model_name: str = MODEL_NAME) -> np.ndarray:
    """Косинус для набора пар с кэшированием на диск (эмбеддинги считать долго)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{cache_key}.npy"

    if path.exists():
        cached = np.load(path)
        if cached.shape[0] == len(split):
            return cached

    values = pair_cosine(split.left, split.right, model_name=model_name)
    np.save(path, values)
    return values
