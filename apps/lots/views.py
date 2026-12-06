"""Lot views. Phase 2: the public quick check."""

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from apps.common.i18n import get_lang

from .forms import QuickCheckForm
from .services import QuickResult, quick_estimate

QUICK_INITIAL = {"crop": "tomato", "maturity": "red", "hours": 6, "storage": "shade"}


def shown_values(result: QuickResult) -> dict:
    """Rounded numbers for display: whole hours, days to one decimal, percentages."""
    est = result.estimate
    return {
        "low_h": round(est.remaining_hours_pessimistic),
        "high_h": round(est.remaining_hours_optimistic),
        "low_days": f"{est.remaining_hours_pessimistic / 24:.1f}",
        "high_days": f"{est.remaining_hours_optimistic / 24:.1f}",
        "spoiled": est.remaining_hours_optimistic <= 0,
        "offset": f"{result.offset:+g}",
        "offsets": {k: f"{v:+g}" for k, v in settings.STORAGE_CONDITION_OFFSETS.items()},
        "tight_pct": round(settings.RISK_TIGHT_FROM * 100),
        "unsafe_pct": round(settings.RISK_UNSAFE_ABOVE * 100),
        "past_days": settings.WEATHER_PAST_DAYS,
        "forecast_days": settings.WEATHER_FORECAST_DAYS,
    }


@require_GET
def quick(request: HttpRequest) -> HttpResponse:
    """
    Public shelf life check, no login.

    With query parameters the form is validated and the estimate shown. An
    HTMX request gets only the panel (form plus result); others get the page.
    """
    lang = get_lang(request)
    context = {}
    if "crop" in request.GET:
        form = QuickCheckForm(request.GET, lang=lang)
        if form.is_valid():
            data = form.cleaned_data
            crop, district = data["crop_obj"], data["district"]
            result = quick_estimate(crop, district, data["hours"], data["storage"], timezone.now())
            context.update(
                result=result,
                crop=crop,
                district=district,
                shown=shown_values(result),
                crop_note=settings.CROP_RESULT_NOTES.get(crop.slug),
            )
    else:
        initial = dict(QUICK_INITIAL)
        if request.user.is_authenticated and request.user.district_id:
            initial["district"] = request.user.district_id
        form = QuickCheckForm(initial=initial, lang=lang)
    context["form"] = form
    template = "lots/_quick_panel.html" if request.headers.get("HX-Request") else "lots/quick.html"
    return render(request, template, context)
