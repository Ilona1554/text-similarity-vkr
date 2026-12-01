"""Регистрация моделей документов в стандартной админке."""
from django.contrib import admin

from documents.models import Document, DocumentChunk


class DocumentChunkInline(admin.TabularInline):
    model = DocumentChunk
    extra = 0
    fields = ("index", "char_start", "char_end", "text")
    readonly_fields = ("char_start", "char_end")


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = (
        "title", "owner", "file_type", "status", "word_count", "is_corpus", "created_at",
    )
    list_filter = ("file_type", "status", "is_corpus", "language")
    search_fields = ("title", "content")
    readonly_fields = ("content_hash", "char_count", "word_count", "sentence_count", "created_at")
    inlines = [DocumentChunkInline]
    date_hierarchy = "created_at"


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = ("document", "index", "char_start", "char_end")
    search_fields = ("text", "document__title")
