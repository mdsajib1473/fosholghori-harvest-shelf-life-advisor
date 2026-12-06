"""Forms for lots. Phase 2: the public quick check."""

from django import forms
from django.conf import settings

from apps.accounts.forms import DistrictChoiceField
from apps.common.i18n import translate, to_lang_digits

from .models import Crop, District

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
        self.fields["hours"].widget.attrs.update({"inputmode": "numeric", "min": 0, "max": max_hours})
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
