"""Графики для отчёта: матрица ошибок, ROC-кривая, распределения, важность признаков."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # файлы без графического окна (сервер, CI)

import matplotlib.pyplot as plt  # noqa: E402
from sklearn.metrics import roc_curve  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIGURES_DIR = PROJECT_ROOT / "docs" / "figures"


def _save(figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)
    return path


def plot_confusion_matrix(matrix: list[list[int]], path: Path) -> Path:
    """Матрица ошибок 2×2."""
    figure, axes = plt.subplots(figsize=(4.2, 3.6))
    image = axes.imshow(matrix, cmap="Blues")
    axes.set_xticks([0, 1], labels=["не пересказ", "пересказ"])
    axes.set_yticks([0, 1], labels=["не пересказ", "пересказ"])
    axes.set_xlabel("Предсказание")
    axes.set_ylabel("Факт")
    axes.set_title("Матрица ошибок")
    for row in range(2):
        for column in range(2):
            axes.text(
                column,
                row,
                str(matrix[row][column]),
                ha="center",
                va="center",
                color="white" if matrix[row][column] > max(max(matrix)) / 2 else "black",
                fontsize=12,
            )
    figure.colorbar(image, ax=axes, fraction=0.046, pad=0.04)
    return _save(figure, path)


def plot_roc_curve(labels: list[int], probabilities: list[float], path: Path) -> Path:
    """ROC-кривая с значением AUC."""
    fpr, tpr, _ = roc_curve(labels, probabilities)
    from sklearn.metrics import auc

    figure, axes = plt.subplots(figsize=(4.2, 3.6))
    axes.plot(fpr, tpr, label=f"AUC = {auc(fpr, tpr):.3f}", color="#0d6efd")
    axes.plot([0, 1], [0, 1], linestyle="--", color="#adb5bd", label="случайная модель")
    axes.set_xlabel("Доля ложных срабатываний")
    axes.set_ylabel("Доля верных срабатываний")
    axes.set_title("ROC-кривая")
    axes.legend(loc="lower right", fontsize=9)
    return _save(figure, path)


def plot_score_distribution(labels: list[int], probabilities: list[float], path: Path) -> Path:
    """Распределение вероятности модели по классам."""
    positives = [p for p, label in zip(probabilities, labels) if label == 1]
    negatives = [p for p, label in zip(probabilities, labels) if label == 0]

    figure, axes = plt.subplots(figsize=(5.6, 3.4))
    bins = [index / 20 for index in range(21)]
    axes.hist(negatives, bins=bins, alpha=0.65, label="не пересказ", color="#dc3545")
    axes.hist(positives, bins=bins, alpha=0.65, label="пересказ", color="#198754")
    axes.set_xlabel("Вероятность «пересказ»")
    axes.set_ylabel("Количество пар")
    axes.set_title("Распределение оценок модели")
    axes.legend(fontsize=9)
    return _save(figure, path)


def plot_feature_importance(rows: list[dict], path: Path) -> Path:
    """Горизонтальная диаграмма коэффициентов модели."""
    ordered = list(reversed(rows))
    names = [item["feature"] for item in ordered]
    values = [item["coefficient"] for item in ordered]
    colors = ["#198754" if value >= 0 else "#dc3545" for value in values]

    figure, axes = plt.subplots(figsize=(6.4, 4.2))
    axes.barh(names, values, color=colors)
    axes.axvline(0, color="#6c757d", linewidth=0.8)
    axes.set_xlabel("Коэффициент логистической регрессии")
    axes.set_title("Вклад признаков")
    return _save(figure, path)


def save_all_figures(
    *,
    metrics: dict,
    labels: list[int],
    probabilities: list[float],
    feature_importance: list[dict],
    figures_dir: Path = FIGURES_DIR,
) -> list[Path]:
    """Сохранить полный набор графиков и вернуть пути."""
    paths = [
        plot_confusion_matrix(metrics["confusion_matrix"], figures_dir / "confusion_matrix.png"),
        plot_roc_curve(labels, probabilities, figures_dir / "roc_curve.png"),
        plot_score_distribution(labels, probabilities, figures_dir / "score_distribution.png"),
        plot_feature_importance(feature_importance, figures_dir / "feature_importance.png"),
    ]
    return paths
