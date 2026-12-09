"""Lot views: the public quick check, and the farmer's lots with their rescue plan."""

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.accounts.decorators import farmer_required
from apps.common.i18n import get_lang, to_lang_digits, translate
from apps.engine.rescue import NOW

from apps.market.services import can_see_contact

from .forms import AdviceForm, LotForm, QuickCheckForm, option_forms
from .models import Lot, SaleOption
from .services import OptionInput, RescuePlan, ShelfLifeResult, hours_since, lot_shelf_life, rescue_plan, shelf_life

QUICK_INITIAL = {"crop": "tomato", "maturity": "red", "hours": 6, "storage": "shade"}


def shown_values(result: ShelfLifeResult) -> dict:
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
            result = shelf_life(crop, district, data["hours"], data["storage"], timezone.now())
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


def owned_lot(request: HttpRequest, pk: int) -> Lot:
    """The lot if it belongs to the signed in farmer, else 404 (no hint that it exists)."""
    return get_object_or_404(Lot.objects.select_related("crop", "district"), pk=pk, farmer=request.user)


def shelf_context(lot: Lot, result: ShelfLifeResult) -> dict:
    """Context for the shared shelf life partial."""
    return {
        "result": result,
        "shown": shown_values(result),
        "crop": lot.crop,
        "district": lot.district,
        "crop_note": settings.CROP_RESULT_NOTES.get(lot.crop.slug),
    }


@farmer_required
@require_GET
def dashboard(request: HttpRequest) -> HttpResponse:
    """The farmer's open lots, the one that may spoil first at the top, then closed lots."""
    now = timezone.now()
    entries = []
    for lot in Lot.objects.filter(farmer=request.user).exclude(status=Lot.Status.CLOSED).select_related("crop", "district"):
        result = lot_shelf_life(lot, now)
        entries.append({"lot": lot, "result": result, "shown": shown_values(result), "age": hours_since(lot.harvested_at, now)})
    entries.sort(key=lambda e: (e["result"].estimate.remaining_hours_pessimistic, e["lot"].pk))
    closed = Lot.objects.filter(farmer=request.user, status=Lot.Status.CLOSED).select_related("crop", "district")[:20]
    return render(request, "lots/dashboard.html", {"entries": entries, "closed": closed})


@farmer_required
@require_http_methods(["GET", "POST"])
def lot_create(request: HttpRequest) -> HttpResponse:
    """Add a lot. The district defaults to the farmer's own."""
    lang = get_lang(request)
    form = LotForm(request.POST or None, lang=lang, initial={"district": request.user.district_id})
    if request.method == "POST" and form.is_valid():
        lot = form.save(commit=False)
        lot.farmer = request.user
        lot.save()
        messages.success(request, translate("msg_lot_saved_draft", lang))
        return redirect("lot_detail", pk=lot.pk)
    return render(request, "lots/lot_form.html", {"form": form, "title_key": "lot_create_title"})


@farmer_required
@require_http_methods(["GET", "POST"])
def lot_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Change a lot that is not closed."""
    lang = get_lang(request)
    lot = owned_lot(request, pk)
    if lot.status == Lot.Status.CLOSED:
        messages.error(request, translate("msg_lot_is_closed", lang))
        return redirect("lot_detail", pk=lot.pk)
    form = LotForm(request.POST or None, instance=lot, lang=lang)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, translate("msg_lot_saved", lang))
        return redirect("lot_detail", pk=lot.pk)
    return render(request, "lots/lot_form.html", {"form": form, "lot": lot, "title_key": "lot_edit_title"})


@farmer_required
@require_POST
def lot_publish(request: HttpRequest, pk: int) -> HttpResponse:
    """Draft to listed, so buyers see it on the board. An expired lot cannot be listed."""
    from apps.market.services import is_expired

    lot = owned_lot(request, pk)
    lang = get_lang(request)
    if lot.status != Lot.Status.DRAFT:
        messages.error(request, translate("msg_publish_draft_only", lang))
    elif is_expired(lot, timezone.now()):
        messages.error(request, translate("msg_lot_expired", lang))
    else:
        lot.status = Lot.Status.LISTED
        lot.save(update_fields=["status", "updated_at"])
        messages.success(request, translate("msg_lot_published", lang))
    return redirect("lot_detail", pk=lot.pk)


@farmer_required
@require_POST
def lot_close(request: HttpRequest, pk: int) -> HttpResponse:
    """Mark a lot closed."""
    lot = owned_lot(request, pk)
    lot.status = Lot.Status.CLOSED
    lot.save(update_fields=["status", "updated_at"])
    messages.success(request, translate("msg_lot_closed", get_lang(request)))
    return redirect("lot_dashboard")


def option_initial(lot: Lot) -> tuple[dict, bool]:
    """Initial option values per kind: the saved options, or the sample values. Second item: is sample."""
    saved = list(lot.sale_options.all())
    if saved:
        return {
            o.kind: {
                "price_per_kg": o.price_per_kg,
                "transport_cost": o.transport_cost,
                "other_cost": o.other_cost,
                "hours": o.hours,
                "condition": o.condition,
            }
            for o in saved
        }, all(o.is_sample for o in saved)
    return {kind: dict(values) for kind, values in settings.SAMPLE_SALE_OPTIONS.items()}, True


def inputs_from(values: dict) -> list[OptionInput]:
    """Engine inputs, sell now first, from per kind values (initial or cleaned)."""
    return [
        OptionInput(
            kind=kind,
            price_per_kg=float(v["price_per_kg"]),
            transport_cost=float(v["transport_cost"]),
            other_cost=float(v["other_cost"]),
            hours=int(v["hours"]),
            condition=v["condition"],
        )
        for kind, v in sorted(values.items(), key=lambda item: SaleOption.Kind.values.index(item[0]))
    ]


def save_options(lot: Lot, values: dict) -> None:
    """Replace the lot's sale options with the entered ones (one delete, one insert)."""
    options = []
    for kind, v in values.items():
        hold = kind == SaleOption.Kind.HOLD
        options.append(
            SaleOption(
                lot=lot,
                kind=kind,
                price_per_kg=v["price_per_kg"],
                transport_cost=v["transport_cost"],
                other_cost=v["other_cost"],
                travel_hours=0 if hold else v["hours"],
                hold_hours=v["hours"] if hold else 0,
                condition=v["condition"],
                is_sample=False,
            )
        )
    with transaction.atomic():
        lot.sale_options.all().delete()
        SaleOption.objects.bulk_create(options)


def taka(value: float, lang: str) -> str:
    """Whole taka with thousands separators, in the interface digits."""
    return to_lang_digits(f"{value:,.0f}", lang)


def plan_display(plan: RescuePlan, lang: str) -> dict:
    """
    Formatted rows and the recommendation reason. Every number comes from the plan (the engine).

    bar_pct scales each net to the largest net, for the ledger's bars; a net
    of zero or less draws no bar.
    """
    top_net = max(row.result.option.net for row in plan.rows)
    rows = []
    for index, row in enumerate(plan.rows):
        res = row.result
        used_low, used_high = round(res.used_optimistic * 100), round(res.used_pessimistic * 100)
        left_low, left_high = round(row.remaining_after[0]), round(row.remaining_after[1])
        if res.break_even_loss is None:
            break_even = translate("break_even_na", lang)
        elif res.break_even_loss <= 0:
            break_even = translate("break_even_never", lang)
        else:
            break_even = translate("break_even_value", lang, pct=round(res.break_even_loss * 100))
        rows.append(
            {
                "title": translate(f"option_{row.option.kind}", lang),
                "net": taka(res.option.net, lang),
                "bar_pct": round(100 * res.option.net / top_net) if top_net > 0 and res.option.net > 0 else 0,
                "used": translate("pct_single", lang, n=used_high) if used_low == used_high else translate("pct_range", lang, low=used_low, high=used_high),
                "left": translate("hours_about", lang, n=left_low) if left_low == left_high else translate("hours_range", lang, low=left_low, high=left_high),
                "band": res.band,
                "break_even": break_even,
                "recommended": index == plan.recommendation.index,
            }
        )
    best = plan.recommended
    if plan.recommendation.all_unsafe:
        reason = translate("rec_all_unsafe", lang)
    else:
        reason = translate("rec_normal", lang, option=translate(f"option_{best.option.kind}", lang), net=taka(best.result.option.net, lang))
    return {"rows": rows, "reason": reason, "all_unsafe": plan.recommendation.all_unsafe}


def detail_context(request: HttpRequest, lot: Lot, forms: list | None = None, values: dict | None = None, sample: bool = False) -> dict:
    """Everything the lot page and the plan partial need."""
    lang = get_lang(request)
    now = timezone.now()
    if values is None:
        values, sample = option_initial(lot)
    if forms is None:
        forms = option_forms(lang, initial=values)
    context = {
        "lot": lot,
        "option_forms": forms,
        "plan_is_sample": sample,
        "age": hours_since(lot.harvested_at, now),
        "advice_form": AdviceForm(lang=lang),
        "groq_model": settings.GROQ_MODEL,
        "rate_limit": settings.RATE_LIMIT_ADVICE_PER_HOUR,
        "buy_requests": [
            {"request": r, "contact": can_see_contact(request.user, r)}
            for r in lot.buy_requests.select_related("buyer").order_by("status", "-created_at")
        ],
    }
    if lot.status != Lot.Status.CLOSED and NOW in values:
        plan = rescue_plan(lot, inputs_from(values), now)
        context.update(shelf_context(lot, plan.shelf_life), plan=plan_display(plan, lang))
    else:
        context.update(shelf_context(lot, lot_shelf_life(lot, now)))
    return context


@farmer_required
@require_GET
def lot_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """Shelf life, weather source and the rescue plan (saved options, or sample values)."""
    lot = owned_lot(request, pk)
    return render(request, "lots/lot_detail.html", detail_context(request, lot))


@farmer_required
@require_POST
def lot_plan(request: HttpRequest, pk: int) -> HttpResponse:
    """Validate and save the options, then show the plan. HTMX gets the plan panel only."""
    lot = owned_lot(request, pk)
    if lot.status == Lot.Status.CLOSED:
        messages.error(request, translate("msg_lot_is_closed", get_lang(request)))
        return redirect("lot_detail", pk=lot.pk)
    forms = option_forms(get_lang(request), data=request.POST)
    if all(f.is_valid() for f in forms):
        values = {f.kind: f.cleaned_data for f in forms if not f.cleaned_data["skip"]}
        save_options(lot, values)
        context = detail_context(request, lot, forms=forms, values=values, sample=False)
    else:
        context = detail_context(request, lot, forms=forms, values={})
        context["plan_invalid"] = True
    template = "lots/_plan_panel.html" if request.headers.get("HX-Request") else "lots/lot_detail.html"
    return render(request, template, context)


@farmer_required
@require_POST
def lot_advice(request: HttpRequest, pk: int) -> HttpResponse:
    """Answer a handling question for this lot's crop from the indexed documents (HTMX panel)."""
    from apps.knowledge.answer import advise

    lot = owned_lot(request, pk)
    lang = get_lang(request)
    form = AdviceForm(request.POST, lang=lang)
    context = {"lot": lot, "advice_form": form, "groq_model": settings.GROQ_MODEL, "rate_limit": settings.RATE_LIMIT_ADVICE_PER_HOUR}
    if form.is_valid():
        context["advice"] = advise(form.cleaned_data["question"], lot.crop.name_en.lower(), user=request.user, lot=lot)
    if request.headers.get("HX-Request"):
        return render(request, "lots/_advice_panel.html", context)
    return render(request, "lots/lot_detail.html", {**detail_context(request, lot), **context})
