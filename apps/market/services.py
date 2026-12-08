"""
Marketplace rules: which lots buyers see, and what happens when a farmer
accepts or declines a request. Shelf life numbers come from the lots
services (the engine); this module only orders, filters and changes status.
"""

from dataclasses import dataclass
from datetime import datetime

from django.db import transaction
from django.utils import timezone

from apps.lots.models import Lot
from apps.lots.services import ShelfLifeResult, district_forecasts, hours_since, lot_shelf_life

from .models import BuyRequest


@dataclass(frozen=True)
class BoardEntry:
    """A listed lot with its shelf life right now."""

    lot: Lot
    result: ShelfLifeResult
    age_hours: int


def board_entries(now: datetime, district_id: int | None = None, crop_group: str | None = None) -> list[BoardEntry]:
    """
    Listed lots, least pessimistic remaining time first. Lots whose
    pessimistic remaining life is zero or less are hidden. The weather is
    fetched once per district for the whole page.
    """
    lots = Lot.objects.filter(status=Lot.Status.LISTED).select_related("crop", "district")
    if district_id:
        lots = lots.filter(district_id=district_id)
    if crop_group:
        lots = lots.filter(crop__name_en__iexact=crop_group)
    lots = list(lots)
    forecasts = district_forecasts(lot.district for lot in lots)
    entries = []
    for lot in lots:
        result = lot_shelf_life(lot, now, forecasts)
        if result.estimate.remaining_hours_pessimistic > 0:
            entries.append(BoardEntry(lot=lot, result=result, age_hours=hours_since(lot.harvested_at, now)))
    entries.sort(key=lambda e: (e.result.estimate.remaining_hours_pessimistic, e.lot.pk))
    return entries


def is_expired(lot: Lot, now: datetime) -> bool:
    """Pessimistic remaining life is zero or less."""
    return lot_shelf_life(lot, now).estimate.remaining_hours_pessimistic <= 0


def can_see_contact(user, buy_request: BuyRequest) -> bool:
    """Phone numbers are shared between the lot's farmer and the buyer only after acceptance."""
    if buy_request.status != BuyRequest.Status.ACCEPTED:
        return False
    return user.pk in (buy_request.buyer_id, buy_request.lot.farmer_id)


class RequestNotPending(Exception):
    """The request was already accepted or declined, or the lot is no longer listed."""


def accept(buy_request: BuyRequest) -> None:
    """
    Accept one request: the lot becomes reserved (and leaves the board) and
    every other pending request for the lot is declined.
    """
    with transaction.atomic():
        lot = Lot.objects.select_for_update().get(pk=buy_request.lot_id)
        current = BuyRequest.objects.select_for_update().get(pk=buy_request.pk)
        if current.status != BuyRequest.Status.PENDING or lot.status != Lot.Status.LISTED:
            raise RequestNotPending
        now = timezone.now()
        current.status = BuyRequest.Status.ACCEPTED
        current.decided_at = now
        current.save(update_fields=["status", "decided_at"])
        lot.status = Lot.Status.RESERVED
        lot.save(update_fields=["status", "updated_at"])
        lot.buy_requests.filter(status=BuyRequest.Status.PENDING).update(status=BuyRequest.Status.DECLINED, decided_at=now)


def decline(buy_request: BuyRequest) -> None:
    """Decline one pending request. The lot stays listed."""
    with transaction.atomic():
        current = BuyRequest.objects.select_for_update().get(pk=buy_request.pk)
        if current.status != BuyRequest.Status.PENDING:
            raise RequestNotPending
        current.status = BuyRequest.Status.DECLINED
        current.decided_at = timezone.now()
        current.save(update_fields=["status", "decided_at"])
