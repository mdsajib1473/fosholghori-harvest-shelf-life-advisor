"""Home page, language toggle, health check and the development style guide."""

from django import forms
from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST, require_safe

from apps.engine.shelf_life import estimate
from apps.lots.models import Crop, District
from apps.lots.services import crop_params, risk_thresholds

from .i18n import LANGUAGES, translate

ONE_YEAR = 365 * 24 * 60 * 60


class StyleguideForm(forms.Form):
    """Sample form for the style guide: a select, an input with an error, an input with help text."""

    crop = forms.ChoiceField()
    quantity = forms.IntegerField(min_value=1)
    phone = forms.CharField(required=False)


HERO_EXAMPLE_HOURS = 6
HERO_EXAMPLE_TEMP = 25.0


def hero_example() -> dict | None:
    """Engine estimate for the home page gauge: red tomato at a constant 25 C. None if not seeded."""
    crop = Crop.objects.filter(slug="tomato-red").first()
    if crop is None:
        return None
    est = estimate(crop_params(crop), [HERO_EXAMPLE_TEMP] * 24, HERO_EXAMPLE_HOURS, 0.0, risk_thresholds())
    return {
        "estimate": est,
        "low_h": round(est.remaining_hours_pessimistic),
        "high_h": round(est.remaining_hours_optimistic),
        "hours": HERO_EXAMPLE_HOURS,
    }


@require_GET
def home(request: HttpRequest) -> HttpResponse:
    """Public Bangla first home page: hero with a live gauge, sourced facts, steps, sources."""
    context = {
        "example": hero_example(),
        "crop_count": Crop.objects.count(),
        "district_count": District.objects.count(),
    }
    return render(request, "home.html", context)


@require_POST
def set_language(request: HttpRequest) -> HttpResponse:
    """Store the chosen interface language in a cookie and go back."""
    lang = request.POST.get("lang", "")
    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        next_url = reverse("home")
    response = HttpResponseRedirect(next_url)
    if lang in LANGUAGES:
        response.set_cookie(
            settings.FG_LANG_COOKIE, lang, max_age=ONE_YEAR, samesite="Lax", secure=request.is_secure()
        )
    return response


@require_safe
def healthz(request: HttpRequest) -> JsonResponse:
    """Liveness check for UptimeRobot. Never touches the database."""
    return JsonResponse({"status": "ok"})


@require_GET
def styleguide(request: HttpRequest) -> HttpResponse:
    """Every component in both languages. Available only when DEBUG is on."""
    if not settings.DEBUG:
        raise Http404
    sections = []
    for lang in LANGUAGES:
        crop_options = [("tomato-red", "লাল টমেটো" if lang == "bn" else "Tomato, red"), ("brinjal", "বেগুন" if lang == "bn" else "Brinjal")]
        form = StyleguideForm({f"{lang}-crop": "tomato-red", f"{lang}-quantity": ""}, prefix=lang)
        form.fields["crop"].choices = crop_options
        form.fields["crop"].label = translate("field_crop", lang)
        form.fields["quantity"].label = translate("field_quantity", lang)
        form.fields["quantity"].error_messages["required"] = translate("err_required", lang)
        form.fields["phone"].label = translate("field_phone", lang)
        form.fields["phone"].help_text = translate("help_phone", lang)
        form.is_valid()
        sections.append(
            {
                "lang": lang,
                "form": form,
                "table_headers": [
                    {"label": translate("col_market", lang)},
                    {"label": translate("col_price", lang), "numeric": True},
                    {"label": translate("col_travel", lang), "numeric": True},
                    {"label": translate("col_net", lang), "numeric": True},
                ],
                "table_rows": [
                    [translate("mkt_local", lang), "18", "0.5", "3,450"],
                    [translate("mkt_city", lang), "26", "3", "4,600"],
                ],
                "crop_options": crop_options,
            }
        )
    return render(request, "styleguide.html", {"sections": sections})
