"""Admin for buyer requests."""

from django.contrib import admin

from apps.common.admin_badges import status_badge

from .models import BuyRequest


@admin.register(BuyRequest)
class BuyRequestAdmin(admin.ModelAdmin):
    """Requests with status badges, filters and search."""

    list_display = ("lot", "buyer", "quantity_kg", "offered_price", "status_badge", "is_sample", "created_at")
    list_filter = ("status", "is_sample", "lot__crop", "lot__district__division")
    search_fields = ("buyer__username", "lot__farmer__username", "lot__district__name_en", "lot__district__name_bn")
    autocomplete_fields = ("buyer",)
    raw_id_fields = ("lot",)
    readonly_fields = ("created_at", "decided_at")

    @admin.display(description="Status", ordering="status")
    def status_badge(self, obj: BuyRequest):
        """Status as a colored badge."""
        return status_badge(obj.status, obj.get_status_display())
