"""Admin for source documents and the read only advice log."""

from django.contrib import admin
from django.db.models import Count

from apps.common.admin_badges import status_badge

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

    list_display = ("created_at", "status_badge", "language", "provider", "retrieval_mode", "translated", "user")
    list_filter = ("status", "language", "provider", "retrieval_mode", "translated")
    search_fields = ("question",)

    @admin.display(description="Status", ordering="status")
    def status_badge(self, obj: AdviceLog):
        """Status as a colored badge."""
        return status_badge(obj.status, obj.get_status_display())

    def has_add_permission(self, request) -> bool:
        """Logs are written by the app only."""
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        """Read only."""
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        """Read only."""
        return False
