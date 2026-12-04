"""Подготовка и загрузка наборов данных для обучения.

Основной бенчмарк — MRPC (Microsoft Research Paraphrase Corpus) из состава GLUE:
пары предложений с меткой «пересказ / не пересказ». Данные реальные, не сгенерированные.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "mrpc"

CSV_FIELDS = ("text1", "text2", "label")


@dataclass(frozen=True)
class TextPairSplit:
    """Набор пар текстов с метками."""

    left: list[str]
    right: list[str]
    labels: list[int]

    def __len__(self) -> int:
        return len(self.labels)

    def pairs(self) -> list[tuple[str, str]]:
        return list(zip(self.left, self.right))

    @property
    def positive_ratio(self) -> float:
        if not self.labels:
            return 0.0
        return round(sum(self.labels) / len(self.labels), 4)


def write_csv(path: Path, split: TextPairSplit) -> Path:
    """Сохранить набор в CSV (text1, text2, label)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(CSV_FIELDS)
        for left, right, label in zip(split.left, split.right, split.labels):
            writer.writerow([left.strip(), right.strip(), int(label)])
    return path


def read_csv(path: Path) -> TextPairSplit:
    """Прочитать набор из CSV."""
    left: list[str] = []
    right: list[str] = []
    labels: list[int] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            left.append(row["text1"])
            right.append(row["text2"])
            labels.append(int(row["label"]))
    return TextPairSplit(left=left, right=right, labels=labels)


def download_mrpc(target_dir: Path = DEFAULT_DATA_DIR) -> dict[str, TextPairSplit]:
    """Скачать MRPC через библиотеку datasets и сохранить три CSV.

    Требуется установленный пакет `datasets` и доступ в интернет.
    Для воспроизводимости результат сохраняется в репозиторий.
    """
    from datasets import load_dataset

    dataset = load_dataset("nyu-mll/glue", "mrpc")
    splits: dict[str, TextPairSplit] = {}
    for source, target in (("train", "train"), ("validation", "validation"), ("test", "test")):
        part = dataset[source]
        splits[target] = TextPairSplit(
            left=[str(item) for item in part["sentence1"]],
            right=[str(item) for item in part["sentence2"]],
            labels=[int(item) for item in part["label"]],
        )
        write_csv(target_dir / f"{target}.csv", splits[target])
    return splits


def load_mrpc(target_dir: Path = DEFAULT_DATA_DIR) -> dict[str, TextPairSplit]:
    """Загрузить подготовленные CSV; если их нет — скачать."""
    names = ("train", "validation", "test")
    if not all((target_dir / f"{name}.csv").exists() for name in names):
        return download_mrpc(target_dir)
    return {name: read_csv(target_dir / f"{name}.csv") for name in names}


def dataset_summary(splits: dict[str, TextPairSplit]) -> list[dict]:
    """Сводка по наборам для отчёта и интерфейса."""
    return [
        {
            "name": name,
            "pairs": len(split),
            "positive_ratio": split.positive_ratio,
            "avg_chars": round(
                sum(len(left) + len(right) for left, right in split.pairs()) / (2 * len(split)), 1
            )
            if len(split)
            else 0.0,
        }
        for name, split in splits.items()
    ]
