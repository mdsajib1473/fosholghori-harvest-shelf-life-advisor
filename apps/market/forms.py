"""Buyer request and board filter forms, labelled in the interface language."""

from decimal import Decimal

from django import forms
from django.conf import settings

from apps.accounts.forms import DistrictChoiceField
from apps.common.i18n import translate
from apps.common.sanitize import clean_text
from apps.lots.forms import LocalDecimalField, LocalNumberInput, crop_group, crop_group_label
from apps.lots.models import Crop, District, Lot


class BoardFilterForm(forms.Form):
    """Optional district and crop filters for the buyer board (GET)."""

    district = forms.ModelChoiceField(queryset=District.objects.none(), required=False)
    crop = forms.ChoiceField(required=False)

    def __init__(self, *args, lang: str = "bn", **kwargs):
        """Choices in the interface language, with an "all" option."""
        super().__init__(*args, **kwargs)
        self.fields["district"] = DistrictChoiceField(
            queryset=District.objects.order_by("name_bn" if lang == "bn" else "name_en"),
            lang=lang,
            required=False,
            empty_label=translate("board_all_districts", lang),
        )
        groups = {}
        for crop in Crop.objects.order_by("name_en"):
            groups.setdefault(crop_group(crop), crop_group_label(crop, lang))
        self.fields["crop"].choices = [("", translate("board_all_crops", lang)), *groups.items()]
        self.fields["district"].label = translate("field_district", lang)
        self.fields["crop"].label = translate("field_crop", lang)


class BuyRequestForm(forms.Form):
    """Quantity up to the lot's quantity, a price within the settings bounds, and an optional message."""

    quantity_kg = LocalDecimalField(max_digits=9, decimal_places=1)
    offered_price = LocalDecimalField(max_digits=8, decimal_places=2)
    message = forms.CharField(required=False, max_length=300, widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, lot: Lot, lang: str = "bn", **kwargs):
        """Labels, widgets and errors in the interface language."""
        super().__init__(*args, **kwargs)
        self.lot = lot
        self.lang = lang
        self.fields["quantity_kg"].widget = LocalNumberInput(lang)
        self.fields["offered_price"].widget = LocalNumberInput(lang)
        labels = {
            "quantity_kg": ("field_quantity", translate("help_request_quantity", lang, max=f"{lot.quantity_kg.normalize():f}")),
            "offered_price": ("field_offered_price", None),
            "message": ("field_message", translate("help_message", lang)),
        }
        for name, (label_key, help_text) in labels.items():
            field = self.fields[name]
            field.label = translate(label_key, lang)
            field.help_text = help_text or ""
            field.error_messages.update(
                {"required": translate("err_required", lang), "invalid": translate("err_number", lang), "max_length": translate("err_message", lang)}
            )

    def clean_quantity_kg(self) -> Decimal:
        """More than 0 and not more than the lot holds."""
        value = self.cleaned_data["quantity_kg"]
        if value <= 0 or value > self.lot.quantity_kg:
            raise forms.ValidationError(translate("err_request_quantity", self.lang, max=f"{self.lot.quantity_kg.normalize():f}"))
        return value

    def clean_offered_price(self) -> Decimal:
        """Within PRICE_PER_KG_MIN and PRICE_PER_KG_MAX."""
        value = self.cleaned_data["offered_price"]
        low, high = settings.PRICE_PER_KG_MIN, settings.PRICE_PER_KG_MAX
        if not low <= value <= high:
            raise forms.ValidationError(translate("err_price", self.lang, min=low, max=high))
        return value

    def clean_message(self) -> str:
        """Plain text only."""
        return clean_text(self.cleaned_data.get("message"), max_length=300)
