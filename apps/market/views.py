"""Buyer board, buyer requests, and the farmer's accept and decline actions."""

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.accounts.decorators import buyer_required, farmer_required
from apps.common.i18n import get_lang, translate
from apps.lots.models import Lot
from apps.lots.views import shown_values

from . import services
from .forms import BoardFilterForm, BuyRequestForm
from .models import BuyRequest


@buyer_required
@require_GET
def board(request: HttpRequest) -> HttpResponse:
    """Listed lots that may spoil first at the top, filtered by district and crop."""
    lang = get_lang(request)
    form = BoardFilterForm(request.GET or None, lang=lang)
    district_id = crop = None
    if form.is_valid():
        district_id = form.cleaned_data["district"].pk if form.cleaned_data["district"] else None
        crop = form.cleaned_data["crop"] or None
    entries = services.board_entries(timezone.now(), district_id, crop)
    pending = set(
        BuyRequest.objects.filter(buyer=request.user, status=BuyRequest.Status.PENDING).values_list("lot_id", flat=True)
    )
    rows = [{"entry": e, "shown": shown_values(e.result), "requested": e.lot.pk in pending} for e in entries]
    template = "market/_board_results.html" if request.headers.get("HX-Request") else "market/board.html"
    return render(request, template, {"form": form, "rows": rows})


def listed_lot(pk: int) -> Lot:
    """A listed lot, else 404."""
    return get_object_or_404(Lot.objects.select_related("crop", "district"), pk=pk, status=Lot.Status.LISTED)


@buyer_required
@require_http_methods(["GET", "POST"])
def request_create(request: HttpRequest, pk: int) -> HttpResponse:
    """Send a request for a listed lot that has not expired."""
    lang = get_lang(request)
    lot = listed_lot(pk)
    if services.is_expired(lot, timezone.now()):
        messages.error(request, translate("msg_lot_expired", lang))
        return redirect("market_board")
    form = BuyRequestForm(request.POST or None, lot=lot, lang=lang)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                BuyRequest.objects.create(lot=lot, buyer=request.user, **form.cleaned_data)
        except IntegrityError:
            form.add_error(None, translate("err_request_pending", lang))
        else:
            messages.success(request, translate("msg_request_sent", lang))
            return redirect("my_requests")
    return render(request, "market/request_form.html", {"form": form, "lot": lot})


@buyer_required
@require_GET
def my_requests(request: HttpRequest) -> HttpResponse:
    """The buyer's requests. The farmer's phone appears only on accepted ones."""
    requests = BuyRequest.objects.filter(buyer=request.user).select_related("lot__crop", "lot__district", "lot__farmer")
    rows = [{"request": r, "contact": services.can_see_contact(request.user, r)} for r in requests]
    return render(request, "market/my_requests.html", {"rows": rows})


def farmer_request(request: HttpRequest, pk: int) -> BuyRequest:
    """A request for one of the signed in farmer's lots, else 404."""
    return get_object_or_404(BuyRequest.objects.select_related("lot"), pk=pk, lot__farmer=request.user)


@farmer_required
@require_POST
def request_accept(request: HttpRequest, pk: int) -> HttpResponse:
    """Accept: the lot is reserved and leaves the board; other pending requests are declined."""
    buy_request = farmer_request(request, pk)
    lang = get_lang(request)
    try:
        services.accept(buy_request)
    except services.RequestNotPending:
        messages.error(request, translate("msg_request_not_pending", lang))
    else:
        messages.success(request, translate("msg_request_accepted", lang))
    return redirect("lot_detail", pk=buy_request.lot_id)


@farmer_required
@require_POST
def request_decline(request: HttpRequest, pk: int) -> HttpResponse:
    """Decline one pending request; the lot stays listed."""
    buy_request = farmer_request(request, pk)
    lang = get_lang(request)
    try:
        services.decline(buy_request)
    except services.RequestNotPending:
        messages.error(request, translate("msg_request_not_pending", lang))
    else:
        messages.success(request, translate("msg_request_declined", lang))
    return redirect("lot_detail", pk=buy_request.lot_id)
