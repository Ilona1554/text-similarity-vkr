"""TextSim Desktop: автономный Tkinter-клиент для проверки пары текстов.

Использует ту же лексическую модель `model1.pkl`, что и веб-сервис:
считает 12 признаков, вероятность пересказа и гибридный вердикт.
Работает офлайн, без сервера и базы данных.

Запуск: python desktop/app.py
Сборка: см. desktop/README.md
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from tkinter import BOTH, END, LEFT, RIGHT, X, Y, filedialog, messagebox
import tkinter as tk
from tkinter import ttk

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from joblib import load as load_joblib  # noqa: E402

from ml.features import FEATURE_NAMES, pair_features  # noqa: E402
from similarity.matching import find_matching_fragments  # noqa: E402

APP_TITLE = "TextSim Desktop — проверка схожести текстов"
MODEL_NAME = "ru-lexical v1.0"
VERDICT_LABELS = {
    "duplicate": "Полное совпадение",
    "paraphrase": "Пересказ / высокая близость",
    "related": "Тематическая близость",
    "different": "Разные тексты",
}
VERDICT_COLORS = {
    "duplicate": "#b02a37",
    "paraphrase": "#b8860b",
    "related": "#0d6efd",
    "different": "#495057",
}

DUPLICATE_THRESHOLD = 0.95
PARAPHRASE_THRESHOLD = 0.72
RELATED_THRESHOLD = 0.40
DIFFERENT_THRESHOLD = 0.15
MODEL_LOW_THRESHOLD = 0.35
MODEL_HIGH_THRESHOLD = 0.65

SAMPLE_LEFT = (
    "Центральный банк повысил ключевую ставку до 16 процентов годовых. "
    "Решение принято на заседании совета директоров и вступает в силу с понедельника. "
    "Регулятор объясняет шаг необходимостью сдерживать инфляцию."
)
SAMPLE_RIGHT = (
    "ЦБ поднял ключевую ставку до 16% годовых. Совет директоров принял такое решение, "
    "оно начнёт действовать с понедельника. Банк России связывает решение со сдерживанием инфляции."
)

SCORE_LABELS = {
    "cosine_word": "Косинус TF-IDF (слова)",
    "cosine_char": "Косинус TF-IDF (символы)",
    "cosine": "Итоговый косинус",
    "jaccard": "Jaccard по шинглам",
    "dice": "Dice по шинглам",
    "containment": "Вложенность",
    "token_overlap": "Пересечение токенов",
    "levenshtein": "Левенштейн (норм.)",
    "sequence": "SequenceMatcher",
}


def resource_path(name: str) -> Path:
    """Путь к файлу внутри exe (PyInstaller) или рядом с проектом."""
    base = Path(getattr(sys, "_MEIPASS", ROOT))
    return base / name


def metrics_verdict(scores: dict[str, float]) -> str:
    cosine = scores.get("cosine", 0.0)
    containment = scores.get("containment", 0.0)
    dice_score = scores.get("dice", 0.0)
    overlap = scores.get("token_overlap", 0.0)
    if cosine >= DUPLICATE_THRESHOLD or containment >= DUPLICATE_THRESHOLD:
        return "duplicate"
    if cosine >= PARAPHRASE_THRESHOLD or dice_score >= 0.65 or containment >= 0.80:
        return "paraphrase"
    if cosine >= RELATED_THRESHOLD or overlap >= 0.50:
        return "related"
    if max(cosine, dice_score, overlap) < DIFFERENT_THRESHOLD:
        return "different"
    return "related"


def model_verdict(probability: float | None) -> str:
    if probability is None:
        return "unknown"
    if probability >= MODEL_HIGH_THRESHOLD:
        return "paraphrase"
    if probability <= MODEL_LOW_THRESHOLD:
        return "different"
    return "unknown"


def hybrid_verdict(scores: dict[str, float], probability: float | None) -> tuple[str, str, str]:
    by_metrics = metrics_verdict(scores)
    by_model = model_verdict(probability)
    if scores.get("cosine", 0.0) >= DUPLICATE_THRESHOLD or scores.get("containment", 0.0) >= DUPLICATE_THRESHOLD:
        return "duplicate", by_metrics, "метрики"
    if probability is None:
        return by_metrics, by_metrics, "метрики"
    if by_model != "unknown":
        return by_model, by_metrics, "модель"
    return by_metrics, by_metrics, "гибрид"


def model_label(verdict: str) -> str:
    return {"paraphrase": "Пересказ", "different": "Не пересказ"}.get(verdict, "Не уверена")


def score_values(features: list[float]) -> dict[str, float]:
    values = dict(zip(FEATURE_NAMES, features))
    return {
        "cosine_word": values["cosine_word"],
        "cosine_char": values["cosine_char"],
        "cosine": values["cosine_combined"],
        "jaccard": values["jaccard_3"],
        "dice": values["dice_3"],
        "containment": values["containment"],
        "token_overlap": values["token_overlap"],
        "levenshtein": values["levenshtein"],
        "sequence": values["sequence"],
    }


class DesktopApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.model = None
        self.metrics: dict = {}
        self.result: dict | None = None
        self._load_model()
        self._build_ui()

    def _load_model(self) -> None:
        path = resource_path("model1.pkl")
        if not path.exists():
            raise FileNotFoundError(f"Не найден файл модели: {path}")
        self.model = load_joblib(path)
        metrics_path = resource_path("metrics.json")
        if metrics_path.exists():
            self.metrics = json.loads(metrics_path.read_text(encoding="utf-8"))

    def _build_ui(self) -> None:
        self.root.title(APP_TITLE)
        self.root.geometry("1060x860")
        self.root.minsize(900, 680)

        header = tk.Frame(self.root, bg="#0d6efd", height=64)
        header.pack(fill=X)
        tk.Label(
            header,
            text="TextSim Desktop",
            bg="#0d6efd",
            fg="white",
            font=("Segoe UI", 17, "bold"),
        ).pack(side=LEFT, padx=20, pady=14)
        tk.Label(
            header,
            text="офлайн-проверка двух текстов · модель ru-lexical",
            bg="#0d6efd",
            fg="#dbeafe",
            font=("Segoe UI", 10),
        ).pack(side=LEFT, pady=14)
        tk.Label(
            header,
            text=f"Accuracy {self.metrics.get('accuracy', 0):.4f}",
            bg="#0d6efd",
            fg="white",
            font=("Segoe UI", 10, "bold"),
        ).pack(side=RIGHT, padx=20)

        body = tk.Frame(self.root, bg="#f8fafc")
        body.pack(fill=BOTH, expand=True, padx=16, pady=12)

        panes = tk.PanedWindow(body, orient="horizontal", sashwidth=6, bg="#f8fafc", height=330)
        panes.pack(fill=X, expand=False)

        self.left_text = self._make_text_pane(panes, "Текст 1", "Загрузить текст 1")
        self.right_text = self._make_text_pane(panes, "Текст 2", "Загрузить текст 2")

        controls = tk.Frame(body, bg="#f8fafc")
        controls.pack(fill=X, pady=(10, 6))
        tk.Button(
            controls,
            text="Сравнить тексты",
            command=self.compare,
            bg="#0d6efd",
            fg="white",
            activebackground="#0b5ed7",
            activeforeground="white",
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padx=22,
            pady=8,
        ).pack(side=LEFT)
        tk.Button(
            controls, text="Пример", command=self.fill_sample,
            font=("Segoe UI", 10), padx=14, pady=8,
        ).pack(side=LEFT, padx=8)
        tk.Button(
            controls, text="Очистить", command=self.clear,
            font=("Segoe UI", 10), padx=14, pady=8,
        ).pack(side=LEFT)

        self.summary = tk.Frame(body, bg="white", highlightbackground="#cbd5e1", highlightthickness=1)
        self.summary.pack(fill=X, pady=(4, 8))
        self.verdict_label = tk.Label(
            self.summary, text="Вердикт появится после сравнения",
            bg="white", fg="#475569", font=("Segoe UI", 15, "bold"), anchor="w",
        )
        self.verdict_label.pack(fill=X, padx=16, pady=(12, 2))
        self.details_label = tk.Label(
            self.summary, text="Вставьте два текста длиной не менее 30 символов каждый.",
            bg="white", fg="#475569", font=("Segoe UI", 10), anchor="w",
        )
        self.details_label.pack(fill=X, padx=16, pady=(0, 12))

        table_frame = tk.Frame(body, bg="#f8fafc")
        table_frame.pack(fill=BOTH, expand=True)
        columns = ("metric", "value")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=9)
        self.tree.heading("metric", text="Метрика", anchor="w")
        self.tree.heading("value", text="Значение", anchor="e")
        self.tree.column("metric", width=300, anchor="w")
        self.tree.column("value", width=120, anchor="e")
        for key in SCORE_LABELS:
            self.tree.insert("", END, iid=key, values=(SCORE_LABELS[key], "—"))
        self.tree.pack(side=LEFT, fill=BOTH, expand=True)

        self.status = tk.StringVar(value="Готово. Модель загружена локально.")
        tk.Label(
            self.root, textvariable=self.status, anchor="w", bg="#e2e8f0", fg="#334155",
            font=("Segoe UI", 9), padx=12, pady=5,
        ).pack(fill=X, side="bottom")

    def _make_text_pane(self, parent, title: str, load_label: str) -> tk.Text:
        frame = tk.LabelFrame(parent, text=title, bg="#f8fafc", fg="#1e293b", font=("Segoe UI", 10, "bold"))
        parent.add(frame, minsize=380)
        toolbar = tk.Frame(frame, bg="#f8fafc")
        toolbar.pack(fill=X, padx=8, pady=(6, 0))
        tk.Button(
            toolbar, text=load_label,
            command=lambda: self.load_file(widget),
            font=("Segoe UI", 9), padx=8, pady=3,
        ).pack(side=LEFT)
        tk.Button(
            toolbar, text="Вставить",
            command=lambda: self.paste(widget),
            font=("Segoe UI", 9), padx=8, pady=3,
        ).pack(side=LEFT, padx=(6, 0))
        widget = tk.Text(frame, wrap="word", undo=True, height=12, font=("Segoe UI", 11), relief="flat")
        scroll = tk.Scrollbar(frame, command=widget.yview)
        widget.configure(yscrollcommand=scroll.set)
        widget.pack(side=LEFT, fill=BOTH, expand=True, padx=(8, 0), pady=8)
        scroll.pack(side=RIGHT, fill=Y, pady=8, padx=(0, 8))

        for sequence in ("<Control-v>", "<Control-V>", "<Shift-Insert>"):
            widget.bind(sequence, lambda event, w=widget: self._paste_event(w))
        widget.bind("<Control-a>", lambda event, w=widget: self._select_all(w))
        widget.bind("<Control-A>", lambda event, w=widget: self._select_all(w))
        widget.bind("<Button-3>", lambda event, w=widget: self._context_menu(event, w))
        return widget

    def _paste_event(self, widget: tk.Text) -> str:
        self.paste(widget)
        return "break"

    def _select_all(self, widget: tk.Text) -> str:
        widget.tag_add("sel", "1.0", END)
        widget.mark_set("insert", "1.0")
        return "break"

    def paste(self, widget: tk.Text) -> None:
        try:
            data = self.root.clipboard_get()
        except tk.TclError:
            self.status.set("Буфер обмена пуст.")
            return
        widget.insert("insert", data)
        widget.focus_set()
        self.status.set("Текст вставлен из буфера обмена.")

    def _context_menu(self, event, widget: tk.Text) -> None:
        menu = tk.Menu(widget, tearoff=0)
        menu.add_command(label="Вставить", command=lambda: self.paste(widget))
        menu.add_command(label="Копировать", command=lambda: widget.event_generate("<<Copy>>"))
        menu.add_command(label="Вырезать", command=lambda: widget.event_generate("<<Cut>>"))
        menu.add_separator()
        menu.add_command(label="Выделить всё", command=lambda: self._select_all(widget))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def load_file(self, widget: tk.Text) -> None:
        path = filedialog.askopenfilename(
            title="Выберите текстовый файл",
            filetypes=[("Текст", "*.txt"), ("Все файлы", "*.*")],
        )
        if not path:
            return
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            messagebox.showerror("Ошибка", f"Не удалось прочитать файл:\n{exc}")
            return
        widget.delete("1.0", END)
        widget.insert("1.0", text)
        self.status.set(f"Загружен файл: {Path(path).name}")

    def fill_sample(self) -> None:
        self.left_text.delete("1.0", END)
        self.left_text.insert("1.0", SAMPLE_LEFT)
        self.right_text.delete("1.0", END)
        self.right_text.insert("1.0", SAMPLE_RIGHT)
        self.status.set("Подставлен демонстрационный пример.")
        self.compare()

    def clear(self) -> None:
        self.left_text.delete("1.0", END)
        self.right_text.delete("1.0", END)
        self.verdict_label.configure(text="Вердикт появится после сравнения", fg="#475569")
        self.details_label.configure(text="Вставьте два текста длиной не менее 30 символов каждый.")
        for key in SCORE_LABELS:
            self.tree.item(key, values=(SCORE_LABELS[key], "—"))
        self.status.set("Поля очищены.")

    def compare(self) -> None:
        left = self.left_text.get("1.0", END).strip()
        right = self.right_text.get("1.0", END).strip()
        if len(left) < 30 or len(right) < 30:
            messagebox.showwarning("Мало текста", "Оба текста должны содержать не менее 30 символов.")
            return
        try:
            features = pair_features(left, right)
            probability = float(self.model.predict_proba([features])[0, 1])
            scores = score_values(features)
            fragments = find_matching_fragments(left, right)
            verdict, by_metrics, source = hybrid_verdict(scores, probability)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Ошибка проверки", str(exc))
            return

        self.result = {
            "left_length": len(left),
            "right_length": len(right),
            "probability": round(probability, 4),
            "verdict": verdict,
            "verdict_metrics": by_metrics,
            "verdict_model": model_verdict(probability),
            "source": source,
            "scores": {key: round(value, 4) for key, value in scores.items()},
            "fragments": len(fragments),
        }
        self.verdict_label.configure(text=VERDICT_LABELS[verdict], fg=VERDICT_COLORS[verdict])
        self.details_label.configure(
            text=(
                f"Вероятность пересказа: {probability:.3f}  ·  модель: {model_label(model_verdict(probability))}  ·  "
                f"решение: {source}  ·  совпавших фрагментов: {len(fragments)}  ·  "
                f"длина: {len(left)} / {len(right)} символов"
            )
        )
        for key, value in scores.items():
            self.tree.item(key, values=(SCORE_LABELS[key], f"{value:.3f}"))
        self.status.set("Проверка выполнена локально. Результат носит рекомендательный характер.")

    def capture(self, path: str) -> None:
        from PIL import ImageGrab

        self.root.update()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.update()
        image = ImageGrab.grab(window=self.root.winfo_id())
        image.save(path)


def run_selftest() -> int:
    model = load_joblib(resource_path("model1.pkl"))
    features = pair_features(SAMPLE_LEFT, SAMPLE_RIGHT)
    probability = float(model.predict_proba([features])[0, 1])
    scores = score_values(features)
    verdict, _, source = hybrid_verdict(scores, probability)
    payload = {
        "probability": round(probability, 4),
        "verdict": verdict,
        "source": source,
        "scores": {key: round(value, 4) for key, value in scores.items()},
        "fragments": len(find_matching_fragments(SAMPLE_LEFT, SAMPLE_RIGHT)),
    }
    out = Path(os.environ.get("TEMP", ".")) / "textsim_desktop_selftest.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        return run_selftest()

    root = tk.Tk()
    try:
        root.tk.call("tk", "scaling", 1.25)
    except tk.TclError:
        pass
    app = DesktopApp(root)

    if "--screenshot" in sys.argv:
        index = sys.argv.index("--screenshot")
        target = sys.argv[index + 1] if len(sys.argv) > index + 1 else "desktop_app.png"
        app.fill_sample()
        root.after(600, lambda: (app.capture(target), root.destroy()))
        root.mainloop()
        return 0

    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
