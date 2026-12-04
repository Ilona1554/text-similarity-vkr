"""Подготовка и загрузка наборов данных для обучения.

Основной набор — **ParaPhraser** (русские новостные заголовки, 7 227 пар train и 1 924 test):
1 — точный пересказ, 0 — близкий пересказ, −1 — не пересказ.
В бинарной постановке 1 и 0 объединяются в класс «пересказ», −1 — «не пересказ».

Дополнительный набор — **MRPC** (GLUE): английские пары для кросс-языковой проверки.
Данные реальные, не сгенерированные; после подготовки сохраняются в репозиторий.
"""
from __future__ import annotations

import csv
import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "mrpc"
DEFAULT_RU_DIR = PROJECT_ROOT / "data" / "ru_paraphraser"

CSV_FIELDS = ("text1", "text2", "label")

PARAPHRASER_URL = "https://huggingface.co/datasets/merionum/ru_paraphraser/resolve/main/{name}.jsonl"
RANDOM_STATE = 42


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


def split_holdout(
    split: TextPairSplit, *, ratio: float = 0.1, seed: int = RANDOM_STATE
) -> tuple[TextPairSplit, TextPairSplit]:
    """Отделить валидационную часть от train со стратификацией по классу."""
    indices = list(range(len(split)))
    train_idx, validation_idx = train_test_split(
        indices, test_size=ratio, random_state=seed, stratify=split.labels
    )

    def take(indexes: list[int]) -> TextPairSplit:
        return TextPairSplit(
            left=[split.left[index] for index in indexes],
            right=[split.right[index] for index in indexes],
            labels=[split.labels[index] for index in indexes],
        )

    return take(sorted(train_idx)), take(sorted(validation_idx))


# --- ParaPhraser (русский) ---

def map_paraphraser_label(value: int | str) -> int:
    """Привести метку ParaPhraser к бинарному виду: 1 — пересказ, 0 — нет.

    Исходные метки: 1 — точный пересказ, 0 — близкий пересказ, −1 — не пересказ.
    """
    label = int(value)
    if label in (1, 0):
        return 1
    if label == -1:
        return 0
    raise ValueError(f"Неизвестная метка ParaPhraser: {value}")


def _download_jsonl(url: str) -> list[dict]:
    request = urllib.request.Request(url, headers={"User-Agent": "TextSim/0.1"})
    with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310 - доверенный источник
        payload = response.read().decode("utf-8")
    return [json.loads(line) for line in payload.splitlines() if line.strip()]


def download_ru_paraphraser(
    target_dir: Path = DEFAULT_RU_DIR, *, validation_ratio: float = 0.1
) -> dict[str, TextPairSplit]:
    """Скачать ParaPhraser, разделить train на train/validation и сохранить CSV."""
    splits: dict[str, TextPairSplit] = {}

    for name in ("train", "test"):
        rows = _download_jsonl(PARAPHRASER_URL.format(name=name))
        splits[name] = TextPairSplit(
            left=[str(row["text_1"]) for row in rows],
            right=[str(row["text_2"]) for row in rows],
            labels=[map_paraphraser_label(row["class"]) for row in rows],
        )

    train_part, validation_part = split_holdout(splits["train"], ratio=validation_ratio)

    result = {"train": train_part, "validation": validation_part, "test": splits["test"]}
    for name, split in result.items():
        write_csv(target_dir / f"{name}.csv", split)
    return result


def load_ru_paraphraser(target_dir: Path = DEFAULT_RU_DIR) -> dict[str, TextPairSplit]:
    """Загрузить подготовленный ParaPhraser; если файлов нет — скачать."""
    names = ("train", "validation", "test")
    if not all((target_dir / f"{name}.csv").exists() for name in names):
        return download_ru_paraphraser(target_dir)
    return {name: read_csv(target_dir / f"{name}.csv") for name in names}


# --- MRPC (английский, кросс-языковая проверка) ---

def download_mrpc(target_dir: Path = DEFAULT_DATA_DIR) -> dict[str, TextPairSplit]:
    """Скачать MRPC через библиотеку datasets и сохранить три CSV."""
    from datasets import load_dataset

    dataset = load_dataset("nyu-mll/glue", "mrpc")
    splits: dict[str, TextPairSplit] = {}
    for name in ("train", "validation", "test"):
        part = dataset[name]
        splits[name] = TextPairSplit(
            left=[str(item) for item in part["sentence1"]],
            right=[str(item) for item in part["sentence2"]],
            labels=[int(item) for item in part["label"]],
        )
        write_csv(target_dir / f"{name}.csv", splits[name])
    return splits


def load_mrpc(target_dir: Path = DEFAULT_DATA_DIR) -> dict[str, TextPairSplit]:
    """Загрузить подготовленный MRPC; если файлов нет — скачать."""
    names = ("train", "validation", "test")
    if not all((target_dir / f"{name}.csv").exists() for name in names):
        return download_mrpc(target_dir)
    return {name: read_csv(target_dir / f"{name}.csv") for name in names}


# --- общее ---

def load_dataset_by_name(name: str) -> tuple[str, dict[str, TextPairSplit]]:
    """Диспетчер: вернуть название набора и словарь сплитов."""
    if name == "ru":
        return "ParaPhraser (RU)", load_ru_paraphraser()
    if name == "mrpc":
        return "MRPC (EN)", load_mrpc()
    raise ValueError(f"Неизвестный набор данных: {name}. Допустимы: ru, mrpc.")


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
