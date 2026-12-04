"""Разведочный анализ датасета: баланс классов и распределение длин.

Запуск: python -m ml.eda [ru|mrpc]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

from ml.dataset import TextPairSplit, dataset_summary, load_dataset_by_name
from ml.plots import FIGURES_DIR

COLORS = {"train": "#0d6efd", "validation": "#fd7e14", "test": "#198754"}


def plot_class_balance(splits: dict[str, TextPairSplit], path: Path) -> Path:
    """Доля положительных примеров по наборам."""
    names = list(splits)
    ratios = [splits[name].positive_ratio for name in names]

    figure, axes = plt.subplots(figsize=(5.6, 3.2))
    bars = axes.bar(names, ratios, color=[COLORS.get(name, "#6c757d") for name in names])
    axes.axhline(0.5, linestyle="--", color="#adb5bd", linewidth=0.8)
    axes.set_ylim(0, 1)
    axes.set_ylabel("Доля пересказов")
    axes.set_title("Баланс классов")
    for bar, ratio in zip(bars, ratios):
        axes.text(bar.get_x() + bar.get_width() / 2, ratio + 0.02, f"{ratio:.2f}", ha="center", fontsize=9)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path


def plot_length_distribution(splits: dict[str, TextPairSplit], path: Path) -> Path:
    """Распределение длин текстов в парах."""
    figure, axes = plt.subplots(figsize=(6.0, 3.4))
    for name, split in splits.items():
        lengths = [len(left) + len(right) for left, right in split.pairs()]
        axes.hist(lengths, bins=40, alpha=0.55, label=name, color=COLORS.get(name, "#6c757d"))
    axes.set_xlabel("Суммарная длина пары, символов")
    axes.set_ylabel("Количество пар")
    axes.set_title("Распределение длин текстов")
    axes.legend(fontsize=9)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Разведочный анализ датасета")
    parser.add_argument("dataset", nargs="?", default="ru", choices=["ru", "mrpc"])
    args = parser.parse_args()

    title, splits = load_dataset_by_name(args.dataset)
    target = FIGURES_DIR / args.dataset
    paths = [
        plot_class_balance(splits, target / "class_balance.png"),
        plot_length_distribution(splits, target / "length_distribution.png"),
    ]
    print(title)
    for row in dataset_summary(splits):
        print(
            f"{row['name']:10} пар={row['pairs']:5} "
            f"positive={row['positive_ratio']:.3f} avg_chars={row['avg_chars']:.0f}"
        )
    for path in paths:
        print("сохранено:", path)


if __name__ == "__main__":
    main()
