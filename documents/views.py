"""Представления раздела документов: список, загрузка, карточка."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from documents.forms import DocumentUploadForm
from documents.models import Document
from documents.services import ingest_document, visible_documents

PAGE_SIZE = 10


@login_required
def document_list(request):
    """Список доступных документов с поиском и фильтром по корпусу."""
    queryset = visible_documents(request.user)

    query = request.GET.get("q", "").strip()
    if query:
        queryset = queryset.filter(Q(title__icontains=query) | Q(content__icontains=query))

    only_corpus = request.GET.get("corpus") == "1"
    if only_corpus:
        queryset = queryset.filter(is_corpus=True)

    paginator = Paginator(queryset, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "total": paginator.count,
        "query": query,
        "only_corpus": only_corpus,
    }
    return render(request, "documents/list.html", context)


@login_required
def document_upload(request):
    """Загрузка документа: извлечение текста и сохранение в БД."""
    if request.method == "POST":
        form = DocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded = form.cleaned_data["file"]
            try:
                document = ingest_document(
                    user=request.user,
                    uploaded_file=uploaded,
                    title=form.cleaned_data["title"],
                    is_corpus=form.cleaned_data["is_corpus"],
                )
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                from core.audit import log_action

                log_action(request, "document.upload", obj=document)
                messages.success(
                    request,
                    f"Документ «{document.title}» загружен: "
                    f"{document.word_count} слов, {document.sentence_count} предложений.",
                )
                duplicate = (
                    Document.objects.filter(
                        owner=request.user, content_hash=document.content_hash
                    )
                    .exclude(pk=document.pk)
                    .exists()
                )
                if duplicate:
                    messages.warning(
                        request,
                        "Документ с таким же содержимым уже загружался ранее — "
                        "возможен дубликат.",
                    )
                return redirect("documents:detail", pk=document.pk)
        messages.error(request, "Не удалось загрузить документ. Проверьте файл.")
    else:
        form = DocumentUploadForm()

    return render(request, "documents/upload.html", {"form": form})


@login_required
def document_detail(request, pk: int):
    """Карточка документа: статистика, метаданные и текст."""
    document = get_object_or_404(visible_documents(request.user), pk=pk)
    chunks = document.chunks.order_by("index")
    preview_limit = 20_000
    context = {
        "document": document,
        "chunks": chunks,
        "chunks_count": chunks.count(),
        "preview": document.content[:preview_limit],
        "preview_truncated": len(document.content) > preview_limit,
    }
    return render(request, "documents/detail.html", context)
