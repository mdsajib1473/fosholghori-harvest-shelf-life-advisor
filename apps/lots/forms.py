"""Forms for lots: the public quick check, the lot form and the rescue plan options."""

from datetime import timedelta
from decimal import Decimal

from django import forms
from django.conf import settings
from django.utils import timezone

from apps.accounts.forms import DistrictChoiceField
from apps.common.i18n import from_lang_digits, translate, to_lang_digits

from .models import Crop, District, Lot, SaleOption, StorageCondition

MATURITIES = ("mature green", "red")
MATURITY_KEYS = {"mature green": "maturity_green", "red": "maturity_red"}


def crop_group(crop: Crop) -> str:
    """Chip key for a crop: its English name in lower case (tomato covers both maturities)."""
    return crop.name_en.lower()


def crop_group_label(crop: Crop, lang: str) -> str:
    """Chip label: the crop name without the maturity in brackets."""
    name = crop.name_bn if lang == "bn" else crop.name_en
    return name.split(" (")[0]


class QuickCheckForm(forms.Form):
    """Crop, maturity, hours since harvest, district and storage condition."""

    crop = forms.ChoiceField(widget=forms.RadioSelect)
    maturity = forms.ChoiceField(widget=forms.RadioSelect, required=False)
    hours = forms.IntegerField(min_value=0, max_value=settings.QUICK_MAX_HOURS_SINCE_HARVEST)
    district = forms.ModelChoiceField(queryset=District.objects.none())
    storage = forms.ChoiceField(widget=forms.RadioSelect)

    def __init__(self, *args, lang: str = "bn", **kwargs):
        """Fill choices and labels in the interface language."""
        super().__init__(*args, **kwargs)
        self.lang = lang
        self.crops = list(Crop.objects.all())
        groups = {}
        for crop in self.crops:
            groups.setdefault(crop_group(crop), crop_group_label(crop, lang))
        self.fields["crop"].choices = list(groups.items())
        self.fields["maturity"].choices = [(m, translate(MATURITY_KEYS[m], lang)) for m in MATURITIES]
        max_hours = settings.QUICK_MAX_HOURS_SINCE_HARVEST
        self.fields["hours"] = LocalIntegerField(min_value=0, max_value=max_hours, widget=LocalNumberInput(lang, decimal=False))
        self.fields["district"] = DistrictChoiceField(
            queryset=District.objects.order_by("name_bn" if lang == "bn" else "name_en"),
            lang=lang,
            empty_label=translate("choose_district", lang),
        )
        self.fields["storage"].choices = [
            (key, translate(f"storage_{key}", lang, offset=to_lang_digits(f"{offset:+g}", lang)))
            for key, offset in settings.STORAGE_CONDITION_OFFSETS.items()
        ]
        labels = {
            "crop": "field_crop",
            "maturity": "field_maturity",
            "hours": "field_hours",
            "district": "field_district",
            "storage": "field_storage",
        }
        for name, key in labels.items():
            self.fields[name].label = translate(key, lang)
            self.fields[name].error_messages["required"] = translate("err_required", lang)
        self.fields["hours"].help_text = translate("help_hours", lang, max=max_hours)
        hours_error = translate("err_hours", lang, max=max_hours)
        self.fields["hours"].error_messages.update({"min_value": hours_error, "max_value": hours_error, "invalid": hours_error})

    def clean(self) -> dict:
        """Resolve the chip and maturity to one Crop row."""
        cleaned = super().clean()
        group = cleaned.get("crop")
        if not group:
            return cleaned
        matches = [c for c in self.crops if crop_group(c) == group]
        if len(matches) > 1:
            maturity = cleaned.get("maturity")
            matches = [c for c in matches if c.maturity == maturity]
            if not matches:
                self.add_error("maturity", translate("err_required", self.lang))
                return cleaned
        cleaned["crop_obj"] = matches[0]
        return cleaned


class LocalNumberInput(forms.TextInput):
    """Text input for numbers that shows Bangla digits in Bangla mode and opens a number keypad."""

    def __init__(self, lang: str = "bn", decimal: bool = True, attrs: dict | None = None):
        """Remember the language; set inputmode for phone keypads."""
        super().__init__(attrs={"inputmode": "decimal" if decimal else "numeric", "autocomplete": "off", **(attrs or {})})
        self.lang = lang

    def format_value(self, value: object) -> str | None:
        """Show whole numbers without a trailing .0, in the interface digits."""
        if value is None or value == "":
            return None
        if isinstance(value, Decimal | float) and value == int(value):
            value = int(value)
        return to_lang_digits(value, self.lang)


class LocalDecimalField(forms.DecimalField):
    """Decimal field that accepts Bangla digits."""

    def to_python(self, value: object) -> Decimal | None:
        """Convert Bangla digits before parsing."""
        return super().to_python(from_lang_digits(value))


class LocalIntegerField(forms.IntegerField):
    """Integer field that accepts Bangla digits."""

    def to_python(self, value: object) -> int | None:
        """Convert Bangla digits before parsing."""
        return super().to_python(from_lang_digits(value))


class CropChoiceField(forms.ModelChoiceField):
    """Crop select labelled in the interface language, with maturity."""

    def __init__(self, *args, lang: str = "bn", **kwargs):
        """Remember the language used for option labels."""
        self.lang = lang
        super().__init__(*args, **kwargs)

    def label_from_instance(self, obj: Crop) -> str:
        """Bangla name (which carries the maturity) or English name with maturity."""
        if self.lang == "bn":
            return obj.name_bn
        return f"{obj.name_en} ({obj.maturity})" if obj.maturity else obj.name_en


def storage_choices(lang: str) -> list[tuple[str, str]]:
    """Storage conditions with their offset, labelled in the interface language."""
    return [
        (key, translate(f"storage_{key}", lang, offset=to_lang_digits(f"{offset:+g}", lang)))
        for key, offset in settings.STORAGE_CONDITION_OFFSETS.items()
    ]


class LotForm(forms.ModelForm):
    """Create or edit a lot with bounded quantity and a harvest time in the last 72 hours."""

    class Meta:
        model = Lot
        fields = ("crop", "quantity_kg", "harvested_at", "district", "storage_condition")

    def __init__(self, *args, lang: str = "bn", now=None, **kwargs):
        """Labels, help text, widgets and error messages in the given language."""
        super().__init__(*args, **kwargs)
        self.lang = lang
        self.now = now or timezone.now()
        max_kg = settings.LOT_MAX_QUANTITY_KG
        max_hours = settings.LOT_MAX_HOURS_SINCE_HARVEST
        self.fields["crop"] = CropChoiceField(
            queryset=Crop.objects.order_by("name_en", "maturity"), lang=lang, empty_label=translate("choose_crop", lang)
        )
        self.fields["district"] = DistrictChoiceField(
            queryset=District.objects.order_by("name_bn" if lang == "bn" else "name_en"),
            lang=lang,
            empty_label=translate("choose_district", lang),
        )
        self.fields["quantity_kg"] = LocalDecimalField(max_digits=9, decimal_places=1, widget=LocalNumberInput(lang))
        self.fields["harvested_at"] = forms.DateTimeField(
            input_formats=["%Y-%m-%dT%H:%M"],
            widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        )
        self.fields["storage_condition"] = forms.ChoiceField(choices=storage_choices(lang), widget=forms.RadioSelect)
        labels = {
            "crop": ("field_crop", None),
            "quantity_kg": ("field_quantity", translate("help_quantity", lang, max=max_kg)),
            "harvested_at": ("field_harvested_at", translate("help_harvested_at", lang, max=max_hours)),
            "district": ("field_district", None),
            "storage_condition": ("field_storage", None),
        }
        for name, (label_key, help_text) in labels.items():
            field = self.fields[name]
            field.label = translate(label_key, lang)
            field.help_text = help_text or ""
            field.error_messages["required"] = translate("err_required", lang)
            field.error_messages["invalid"] = translate("err_number", lang)
        self.fields["harvested_at"].error_messages["invalid"] = translate("err_required", lang)
        if not self.instance.pk and not self.is_bound:
            self.initial.setdefault("harvested_at", timezone.localtime(self.now).replace(second=0, microsecond=0))
            self.initial.setdefault("storage_condition", StorageCondition.SHADE)

    def clean_quantity_kg(self) -> Decimal:
        """More than 0 and up to the settings limit."""
        value = self.cleaned_data["quantity_kg"]
        if value is None or value <= 0 or value > settings.LOT_MAX_QUANTITY_KG:
            raise forms.ValidationError(translate("err_quantity", self.lang, max=settings.LOT_MAX_QUANTITY_KG))
        return value

    def clean_harvested_at(self):
        """Not in the future (one minute of clock slack) and within the last 72 hours."""
        value = self.cleaned_data["harvested_at"]
        max_hours = settings.LOT_MAX_HOURS_SINCE_HARVEST
        if self.instance.pk and value == self.instance.harvested_at:
            return value  # unchanged on edit: the lot may have aged past the window since it was created
        if value > self.now + timedelta(minutes=1):
            raise forms.ValidationError(translate("err_harvest_future", self.lang))
        if value < self.now - timedelta(hours=max_hours):
            raise forms.ValidationError(translate("err_harvest_old", self.lang, max=max_hours))
        return value


OPTION_KINDS = (SaleOption.Kind.NOW, SaleOption.Kind.MARKET, SaleOption.Kind.HOLD)


class SaleOptionForm(forms.Form):
    """
    One rescue plan option. The sell now option needs a price; the other two
    are skipped when their price is left empty.
    """

    price_per_kg = LocalDecimalField(required=False, max_digits=8, decimal_places=2)
    transport_cost = LocalDecimalField(required=False, max_digits=10, decimal_places=2)
    other_cost = LocalDecimalField(required=False, max_digits=10, decimal_places=2)
    hours = LocalIntegerField(required=False)
    condition = forms.ChoiceField()

    def __init__(self, *args, kind: str, lang: str = "bn", **kwargs):
        """Labels, widgets and errors for one kind of option in the given language."""
        super().__init__(*args, prefix=kind, **kwargs)
        self.kind = kind
        self.lang = lang
        for name in ("price_per_kg", "transport_cost", "other_cost"):
            self.fields[name].widget = LocalNumberInput(lang)
        self.fields["hours"].widget = LocalNumberInput(lang, decimal=False)
        self.fields["condition"].choices = storage_choices(lang)
        self.fields["price_per_kg"].label = translate("field_price_per_kg", lang)
        self.fields["transport_cost"].label = translate("field_transport_cost", lang)
        self.fields["other_cost"].label = translate("field_other_cost", lang)
        self.fields["hours"].label = translate("field_hold_hours" if kind == SaleOption.Kind.HOLD else "field_travel_hours", lang)
        self.fields["condition"].label = translate("field_condition", lang)
        self.fields["price_per_kg"].required = kind == SaleOption.Kind.NOW
        for field in self.fields.values():
            field.error_messages["required"] = translate("err_required", lang)
            field.error_messages["invalid"] = translate("err_number", lang)

    @property
    def title(self) -> str:
        """Heading for this option."""
        return translate(f"option_{self.kind}", self.lang)

    @property
    def optional(self) -> bool:
        """Market and hold may be skipped."""
        return self.kind != SaleOption.Kind.NOW

    def clean(self) -> dict:
        """Check bounds from settings; mark the option skipped if an optional price is empty."""
        cleaned = super().clean()
        price = cleaned.get("price_per_kg")
        cleaned["skip"] = price is None and self.optional and "price_per_kg" not in self.errors
        if cleaned["skip"]:
            return cleaned
        low, high = settings.PRICE_PER_KG_MIN, settings.PRICE_PER_KG_MAX
        if price is not None and not low <= price <= high:
            self.add_error("price_per_kg", translate("err_price", self.lang, min=low, max=high))
        for name in ("transport_cost", "other_cost"):
            value = cleaned.get(name)
            if value is None and name not in self.errors:
                cleaned[name] = Decimal(0)
            elif value is not None and not 0 <= value <= settings.OPTION_COST_MAX:
                self.add_error(name, translate("err_cost", self.lang, max=settings.OPTION_COST_MAX))
        hours = cleaned.get("hours")
        if hours is None and "hours" not in self.errors:
            cleaned["hours"] = 0
        elif hours is not None and not 0 <= hours <= settings.OPTION_MAX_HOURS:
            self.add_error("hours", translate("err_option_hours", self.lang, max=settings.OPTION_MAX_HOURS))
        return cleaned


def option_forms(lang: str, data: dict | None = None, initial: dict | None = None) -> list[SaleOptionForm]:
    """The three option forms, bound to POST data or filled with initial values per kind."""
    initial = initial or {}
    return [SaleOptionForm(data, kind=kind, lang=lang, initial=initial.get(kind)) for kind in OPTION_KINDS]


class AdviceForm(forms.Form):
    """One handling question about the lot, up to QUESTION_MAX_CHARS characters."""

    question = forms.CharField(max_length=settings.QUESTION_MAX_CHARS, widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, lang: str = "bn", **kwargs):
        """Label, help text and errors in the interface language."""
        super().__init__(*args, **kwargs)
        field = self.fields["question"]
        field.label = translate("field_question", lang)
        field.help_text = translate("help_question", lang)
        field.error_messages.update({"required": translate("err_required", lang), "max_length": translate("err_question", lang)})

    def clean_question(self) -> str:
        """Strip HTML and control characters; empty after cleaning counts as missing."""
        from apps.common.sanitize import clean_text

        value = clean_text(self.cleaned_data["question"], max_length=settings.QUESTION_MAX_CHARS)
        if not value:
            raise forms.ValidationError(self.fields["question"].error_messages["required"])
        return value
