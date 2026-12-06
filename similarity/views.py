"""Представления раздела сравнения текстов."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from documents.models import Document
from similarity.forms import CompareForm, SearchForm
from similarity.matching import highlight_html
from similarity.models import Comparison
from similarity.service import compare_and_save, search_corpus

PREVIEW_LIMIT = 20_000


def visible_comparisons(user):
    """Проверки, доступные пользователю."""
    queryset = Comparison.objects.select_related("left_document", "right_document", "model_used")
    if getattr(user, "is_analyst_role", False):
        return queryset
    return queryset.filter(owner=user)


def _clip_spans(spans: list[tuple[int, int]], limit: int) -> list[tuple[int, int]]:
    return [(start, min(end, limit)) for start, end in spans if start < limit]


@login_required
def compare(request):
    """Форма сравнения пары текстов и запуск проверки."""
    if request.method == "POST":
        form = CompareForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            left_document = form.cleaned_data["resolved_left_document"]
            right_document = form.cleaned_data["resolved_right_document"]
            left_text = form.cleaned_data["resolved_left_text"]
            right_text = form.cleaned_data["resolved_right_text"]

            from ml.services import predict_pair

            probability, ml_model = predict_pair(left_text, right_text)

            comparison = compare_and_save(
                owner=request.user,
                left_text=left_text,
                right_text=right_text,
                left_title=form.cleaned_data["resolved_left_title"],
                right_title=form.cleaned_data["resolved_right_title"],
                left_document=left_document,
                right_document=right_document,
                probability=probability,
                model_used=ml_model,
            )
            detail = f", вероятность модели: {probability:.3f}" if probability is not None else ""
            messages.success(
                request,
                f"Проверка выполнена за {comparison.duration_ms} мс{detail}. "
                f"Найдено фрагментов: {comparison.fragments.count()}.",
            )
            return redirect("similarity:result", pk=comparison.pk)
        messages.error(request, "Проверьте введённые данные.")
    else:
        form = CompareForm(user=request.user)

    recent = visible_comparisons(request.user)[:5]
    return render(request, "similarity/compare.html", {"form": form, "recent": recent})


@login_required
def result(request, pk: int):
    """Результат проверки: метрики, вердикт и совпавшие фрагменты с подсветкой."""
    comparison = get_object_or_404(visible_comparisons(request.user), pk=pk)
    fragments = list(comparison.fragments.all())

    left_preview = comparison.left_text[:PREVIEW_LIMIT]
    right_preview = comparison.right_text[:PREVIEW_LIMIT]
    left_spans = _clip_spans([(f.left_start, f.left_end) for f in fragments], len(left_preview))
    right_spans = _clip_spans([(f.right_start, f.right_end) for f in fragments], len(right_preview))

    scores = [
        ("Косинус TF-IDF (слова)", comparison.scores.get("cosine_word", 0)),
        ("Косинус TF-IDF (символы)", comparison.scores.get("cosine_char", 0)),
        ("Итоговый косинус", comparison.scores.get("cosine", 0)),
        ("Jaccard по шинглам", comparison.scores.get("jaccard", 0)),
        ("Dice по шинглам", comparison.scores.get("dice", 0)),
        ("Вложенность (containment)", comparison.scores.get("containment", 0)),
        ("Пересечение токенов", comparison.scores.get("token_overlap", 0)),
        ("Левенштейн (норм.)", comparison.scores.get("levenshtein", 0)),
        ("SequenceMatcher", comparison.scores.get("sequence", 0)),
    ]

    context = {
        "comparison": comparison,
        "fragments": fragments,
        "scores": scores,
        "left_html": highlight_html(left_preview, left_spans),
        "right_html": highlight_html(right_preview, right_spans),
        "left_truncated": len(comparison.left_text) > PREVIEW_LIMIT,
        "right_truncated": len(comparison.right_text) > PREVIEW_LIMIT,
    }
    return render(request, "similarity/result.html", context)


@login_required
def search(request):
    """Поиск похожих документов в корпусе."""
    form = SearchForm(request.POST or None)
    results: list[dict] = []

    if request.method == "POST" and form.is_valid():
        corpus = Document.objects.filter(
            is_corpus=True, status=Document.Status.EXTRACTED
        ).select_related("owner")
        results = search_corpus(
            query=form.cleaned_data["query"],
            queryset=corpus,
            limit=int(form.cleaned_data["limit"]),
        )
        if not results:
            messages.info(request, "Совпадений среди источников не найдено.")

    return render(
        request,
        "similarity/search.html",
        {"form": form, "results": results, "corpus_size": Document.objects.filter(is_corpus=True).count()},
    )


@login_required
def history(request):
    """История проверок пользователя."""
    queryset = visible_comparisons(request.user)
    paginator = Paginator(queryset, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "similarity/history.html",
        {"page_obj": page_obj, "total": paginator.count},
    )
