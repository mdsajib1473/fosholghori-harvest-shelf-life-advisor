"""Admin for districts, crops, lots and sale options."""

from django.contrib import admin

from apps.common.admin_badges import status_badge

from .models import Crop, District, Lot, SaleOption


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    """Districts with division filter and name search."""

    list_display = ("name_en", "name_bn", "division", "latitude", "longitude")
    list_filter = ("division",)
    search_fields = ("name_en", "name_bn")


@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):
    """Crops with their FAO reference values and sources."""

    list_display = (
        "name_en",
        "maturity",
        "name_bn",
        "ref_temp_low",
        "ref_temp_high",
        "life_days_low",
        "life_days_high",
        "min_safe_temp",
    )
    search_fields = ("name_en", "name_bn", "slug")


class SaleOptionInline(admin.TabularInline):
    """Sale options edited on the lot page."""

    model = SaleOption
    extra = 0


@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    """Lots with status, crop and district filters."""

    list_display = ("crop", "quantity_kg", "farmer", "district", "harvested_at", "status_badge", "is_sample")
    list_filter = ("status", "crop", "district__division", "is_sample")
    search_fields = ("farmer__username", "district__name_en", "district__name_bn")
    autocomplete_fields = ("farmer", "district")
    inlines = [SaleOptionInline]

    @admin.display(description="Status", ordering="status")
    def status_badge(self, obj: Lot):
        """Status as a colored badge."""
        return status_badge(obj.status, obj.get_status_display())
