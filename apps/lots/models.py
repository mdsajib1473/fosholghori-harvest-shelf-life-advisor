"""Reference data for lots: districts and crops."""

from django.db import models


class District(models.Model):
    """One of the 64 districts of Bangladesh with an approximate centre point."""

    class Division(models.TextChoices):
        BARISHAL = "Barishal", "Barishal"
        CHATTOGRAM = "Chattogram", "Chattogram"
        DHAKA = "Dhaka", "Dhaka"
        KHULNA = "Khulna", "Khulna"
        MYMENSINGH = "Mymensingh", "Mymensingh"
        RAJSHAHI = "Rajshahi", "Rajshahi"
        RANGPUR = "Rangpur", "Rangpur"
        SYLHET = "Sylhet", "Sylhet"

    name_en = models.CharField(max_length=60, unique=True)
    name_bn = models.CharField(max_length=60)
    division = models.CharField(max_length=20, choices=Division.choices)
    latitude = models.DecimalField(max_digits=7, decimal_places=4)
    longitude = models.DecimalField(max_digits=7, decimal_places=4)
    source_url = models.URLField(max_length=300)

    class Meta:
        ordering = ["name_en"]

    def __str__(self) -> str:
        """Return the English name, used by the admin."""
        return self.name_en


class Crop(models.Model):
    """A crop at a given maturity with its FAO reference storage values."""

    slug = models.SlugField(max_length=40, unique=True)
    name_en = models.CharField(max_length=60)
    name_bn = models.CharField(max_length=60)
    maturity = models.CharField(max_length=40, blank=True)
    ref_temp_low = models.DecimalField(max_digits=4, decimal_places=1, help_text="Reference storage temperature, C")
    ref_temp_high = models.DecimalField(max_digits=4, decimal_places=1, help_text="Reference storage temperature, C")
    life_days_low = models.PositiveIntegerField(help_text="Storage life at the reference temperature, days")
    life_days_high = models.PositiveIntegerField(help_text="Storage life at the reference temperature, days")
    min_safe_temp = models.DecimalField(
        max_digits=4, decimal_places=1, null=True, blank=True, help_text="Lowest safe temperature, C. Empty if not chilling sensitive"
    )
    source_url = models.URLField(max_length=300, help_text="Source of temperature and storage life")
    min_safe_temp_source_url = models.URLField(max_length=300, blank=True, help_text="Source of the lowest safe temperature")
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["name_en", "maturity"]

    def __str__(self) -> str:
        """Return the English name with maturity, used by the admin."""
        return f"{self.name_en} ({self.maturity})" if self.maturity else self.name_en
