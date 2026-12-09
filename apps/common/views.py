"""Home page, language toggle, health check and the development style guide."""

from django import forms
from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST, require_safe

import csv
from functools import lru_cache

from apps.engine.shelf_life import estimate
from apps.lots.models import Crop, District
from apps.lots.services import OptionInput, ShelfLifeResult, crop_params, plan_from, risk_thresholds

from .i18n import LANGUAGES, get_lang, translate

ONE_YEAR = 365 * 24 * 60 * 60


class StyleguideForm(forms.Form):
    """Sample form for the style guide: a select, an input with an error, an input with help text."""

    crop = forms.ChoiceField()
    quantity = forms.IntegerField(min_value=1)
    phone = forms.CharField(required=False)


HERO_EXAMPLE_HOURS = 6
HERO_EXAMPLE_TEMP = 25.0


def hero_example(crop: Crop | None = None) -> dict | None:
    """Engine estimate for the shelf life tab preview: red tomato at a constant 25 C. None if not seeded."""
    crop = crop or Crop.objects.filter(slug="tomato-red").first()
    if crop is None:
        return None
    est = estimate(crop_params(crop), [HERO_EXAMPLE_TEMP] * 24, HERO_EXAMPLE_HOURS, 0.0, risk_thresholds())
    return {
        "estimate": est,
        "low_h": round(est.remaining_hours_pessimistic),
        "high_h": round(est.remaining_hours_optimistic),
        "hours": HERO_EXAMPLE_HOURS,
    }


# Home page tab previews: sample inputs, every result computed by the engine.
PREVIEW_PLAN_QUANTITY_KG = 500
PREVIEW_BOARD = {"crop": "brinjal", "district": "Jashore", "quantity_kg": 300, "hours": 10, "temp": 28.0}


def preview_plan(lang: str, crop: Crop | None = None) -> dict | None:
    """Rescue plan for the hero sample (red tomato, 6 h, 25 C) with the sample sale options."""
    crop = crop or Crop.objects.filter(slug="tomato-red").first()
    if crop is None:
        return None
    from apps.lots.views import plan_display

    temps = [HERO_EXAMPLE_TEMP] * 96
    est = estimate(crop_params(crop), temps, HERO_EXAMPLE_HOURS, 0.0, risk_thresholds())
    base = ShelfLifeResult(estimate=est, weather_source="sample", offset=0.0, temps=temps)
    options = [OptionInput(kind=kind, **values) for kind, values in settings.SAMPLE_SALE_OPTIONS.items()]
    plan = plan_from(crop_params(crop), base, PREVIEW_PLAN_QUANTITY_KG, 0.0, options)
    return {**plan_display(plan, lang), "quantity": PREVIEW_PLAN_QUANTITY_KG}


def preview_board(crop: Crop | None = None) -> dict | None:
    """One sample board row: brinjal in Jashore, its time left from the engine at a constant 28 C."""
    crop = crop or Crop.objects.filter(slug=PREVIEW_BOARD["crop"]).first()
    district = District.objects.filter(name_en=PREVIEW_BOARD["district"]).first()
    if crop is None or district is None:
        return None
    est = estimate(crop_params(crop), [PREVIEW_BOARD["temp"]] * 96, PREVIEW_BOARD["hours"], 0.0, risk_thresholds())
    return {
        "crop": crop,
        "district": district,
        "quantity_kg": PREVIEW_BOARD["quantity_kg"],
        "hours": PREVIEW_BOARD["hours"],
        "estimate": est,
        "low_h": round(est.remaining_hours_pessimistic),
        "high_h": round(est.remaining_hours_optimistic),
    }


@lru_cache(maxsize=1)
def indexed_documents() -> tuple[dict, ...]:
    """Title, publisher and year of every document listed in data/sources.csv (the advice index)."""
    with open(settings.SOURCES_CSV, encoding="utf-8", newline="") as handle:
        return tuple({"title": r["title"], "publisher": r["publisher"], "year": r["year"]} for r in csv.DictReader(handle))


@require_GET
def home(request: HttpRequest) -> HttpResponse:
    """Public Bangla first home page: hero, sourced facts, tab previews from the engine, sources, FAQ."""
    lang = get_lang(request)
    # One query for both sample crops: each query is a network round trip to the database.
    crops = {c.slug: c for c in Crop.objects.filter(slug__in=["tomato-red", PREVIEW_BOARD["crop"]])}
    tomato, board_crop = crops.get("tomato-red"), crops.get(PREVIEW_BOARD["crop"])
    context = {
        "example": hero_example(tomato) if tomato else None,
        "crop_count": Crop.objects.count(),
        "district_count": District.objects.count(),
        "preview_plan": preview_plan(lang, tomato) if tomato else None,
        "preview_board": preview_board(board_crop) if board_crop else None,
        "documents": indexed_documents(),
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
