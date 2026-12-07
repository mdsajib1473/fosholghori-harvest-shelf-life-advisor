"""Admin for source documents and the read only advice log."""

from django.contrib import admin
from django.db.models import Count

from .models import AdviceLog, SourceDocument


@admin.register(SourceDocument)
class SourceDocumentAdmin(admin.ModelAdmin):
    """Documents with their chunk counts."""

    list_display = ("title", "publisher", "year", "language", "page_count", "chunk_count", "ingested_at")
    search_fields = ("title", "publisher", "file_name")
    readonly_fields = ("content_hash", "ingested_at", "page_count")

    def get_queryset(self, request):
        """Annotate chunk counts."""
        return super().get_queryset(request).annotate(n_chunks=Count("chunks"))

    @admin.display(description="Chunks", ordering="n_chunks")
    def chunk_count(self, obj: SourceDocument) -> int:
        """Number of stored chunks."""
        return obj.n_chunks


@admin.register(AdviceLog)
class AdviceLogAdmin(admin.ModelAdmin):
    """Every advice decision. Read only."""

    list_display = ("created_at", "status", "language", "provider", "retrieval_mode", "translated", "user")
    list_filter = ("status", "language", "provider", "retrieval_mode", "translated")
    search_fields = ("question",)

    def has_add_permission(self, request) -> bool:
        """Logs are written by the app only."""
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        """Read only."""
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        """Read only."""
        return False
