"""Reference data (districts, crops) and farmer lots with their sale options."""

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


class StorageCondition(models.TextChoices):
    """Where produce is kept. Offsets per condition live in settings.STORAGE_CONDITION_OFFSETS."""

    SHADE = "shade", "Shade"
    OPEN_SUN = "open_sun", "Open sun"
    CLOSED_VEHICLE = "closed_vehicle", "Closed vehicle"


class Lot(models.Model):
    """One harvested lot owned by a farmer."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        LISTED = "listed", "Listed"
        RESERVED = "reserved", "Reserved"
        CLOSED = "closed", "Closed"

    farmer = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="lots")
    crop = models.ForeignKey(Crop, on_delete=models.PROTECT, related_name="lots")
    quantity_kg = models.DecimalField(max_digits=9, decimal_places=1)
    harvested_at = models.DateTimeField()
    district = models.ForeignKey(District, on_delete=models.PROTECT, related_name="lots")
    storage_condition = models.CharField(max_length=20, choices=StorageCondition.choices, default=StorageCondition.SHADE)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    is_sample = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-harvested_at"]

    def __str__(self) -> str:
        """Crop, quantity and owner, used by the admin."""
        return f"{self.crop} {self.quantity_kg} kg ({self.farmer})"


class SaleOption(models.Model):
    """One way to sell a lot: now, a farther market, or hold. At most one of each kind per lot."""

    class Kind(models.TextChoices):
        NOW = "now", "Sell now"
        MARKET = "market", "Farther market"
        HOLD = "hold", "Hold"

    lot = models.ForeignKey(Lot, on_delete=models.CASCADE, related_name="sale_options")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    label = models.CharField(max_length=80, blank=True)
    price_per_kg = models.DecimalField(max_digits=8, decimal_places=2)
    transport_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    other_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    travel_hours = models.PositiveSmallIntegerField(default=0)
    hold_hours = models.PositiveSmallIntegerField(default=0)
    condition = models.CharField(max_length=20, choices=StorageCondition.choices, default=StorageCondition.SHADE)
    is_sample = models.BooleanField(default=False)

    class Meta:
        ordering = ["lot", "kind"]
        constraints = [models.UniqueConstraint(fields=["lot", "kind"], name="one_option_per_kind")]

    def __str__(self) -> str:
        """Kind and price, used by the admin."""
        return f"{self.get_kind_display()} {self.price_per_kg}/kg"

    @property
    def hours(self) -> int:
        """Travel hours for a market, hold hours for holding, else travel hours."""
        return self.hold_hours if self.kind == self.Kind.HOLD else self.travel_hours
