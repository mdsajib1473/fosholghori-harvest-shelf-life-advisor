"""Admin for districts and crops."""

from django.contrib import admin

from .models import Crop, District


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
