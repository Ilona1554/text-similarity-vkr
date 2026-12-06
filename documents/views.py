"""Представления раздела документов: список, загрузка, карточка."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.permissions import analyst_required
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


@login_required
@require_POST
def document_delete(request, pk: int):
    """Удалить документ. История проверок сохраняется."""
    document = get_object_or_404(visible_documents(request.user), pk=pk)
    title = document.title
    file_field = document.file
    storage = file_field.storage if file_field else None
    file_name = file_field.name if file_field else ""

    from core.audit import log_action

    log_action(
        request,
        "document.delete",
        obj=document,
        details={"title": title, "owner_id": document.owner_id},
    )

    # Фрагменты удаляются каскадом; в проверках ссылки на документ обнуляются
    # (on_delete=SET_NULL), поэтому тексты и результаты остаются в истории.
    document.delete()

    if file_name and storage is not None:
        try:
            if storage.exists(file_name):
                storage.delete(file_name)
        except (OSError, NotImplementedError):
            pass

    messages.success(
        request,
        f"Документ «{title}» удалён. Проверки с ним остались в истории.",
    )
    return redirect("documents:list")


@login_required
@analyst_required
@require_POST
def toggle_corpus(request, pk: int):
    """Переключить роль документа: источник для поиска ↔ проверяемый документ."""
    document = get_object_or_404(visible_documents(request.user), pk=pk)
    document.is_corpus = not document.is_corpus
    document.save(update_fields=["is_corpus", "updated_at"])

    from core.audit import log_action

    log_action(
        request,
        "document.toggle_corpus",
        obj=document,
        details={"is_corpus": document.is_corpus},
    )

    if document.is_corpus:
        messages.success(request, "Документ отмечен как источник для поиска совпадений.")
    else:
        messages.success(request, "Документ больше не участвует в поиске как источник.")
    return redirect("documents:detail", pk=document.pk)
