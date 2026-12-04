"""Сохранение и загрузка моделей и метрик (реестр артефактов)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "model1.pkl"
METRICS_PATH = PROJECT_ROOT / "metrics.json"
FEATURES_PATH = PROJECT_ROOT / "docs" / "feature_importance.json"


def save_model(model: Any, path: Path = MODEL_PATH) -> Path:
    """Сохранить обученную модель в файл."""
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)
    return path


def load_model(path: Path = MODEL_PATH) -> Any:
    """Загрузить модель из файла."""
    if not path.exists():
        raise FileNotFoundError(
            f"Файл модели не найден: {path}. Обучите модель командой: python main.py train_model"
        )
    return joblib.load(path)


def save_json(payload: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_metrics(metrics: dict, path: Path = METRICS_PATH) -> Path:
    return save_json(metrics, path)


def load_metrics(path: Path = METRICS_PATH) -> dict:
    if not path.exists():
        return {}
    return load_json(path)
