"""
Glue between Django models, the weather client and the pure engine.

All shelf life and rescue numbers come from apps.engine; this module only
gathers inputs (crop values, weather, settings) and passes them in.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.conf import settings

from apps.engine import rescue
from apps.engine.shelf_life import CropParams, Estimate, RiskThresholds, estimate, life_used_during, remaining_from
from apps.weather.client import fetch_forecast, hourly_series

from .models import Crop, District, Lot


@dataclass(frozen=True)
class ShelfLifeResult:
    """Engine estimate plus the weather series and context the page shows with it."""

    estimate: Estimate
    weather_source: str
    offset: float
    temps: list[float]



@dataclass(frozen=True)
class OptionInput:
    """One sale option as entered: kind, money in taka, hours and storage condition."""

    kind: str
    price_per_kg: float
    transport_cost: float
    other_cost: float
    hours: int
    condition: str


@dataclass(frozen=True)
class PlanRow:
    """An evaluated option with the time left after it, from the engine."""

    option: OptionInput
    result: rescue.OptionResult
    remaining_after: tuple[float, float]


@dataclass(frozen=True)
class RescuePlan:
    """All rows, the engine's recommendation and the shelf life it starts from."""

    rows: list[PlanRow]
    recommendation: rescue.Recommendation
    shelf_life: ShelfLifeResult

    @property
    def recommended(self) -> PlanRow:
        """The recommended row."""
        return self.rows[self.recommendation.index]


def crop_params(crop: Crop) -> CropParams:
    """Engine parameters from a Crop row."""
    return CropParams(
        ref_temp_low=float(crop.ref_temp_low),
        ref_temp_high=float(crop.ref_temp_high),
        life_days_low=float(crop.life_days_low),
        life_days_high=float(crop.life_days_high),
        min_safe_temp=None if crop.min_safe_temp is None else float(crop.min_safe_temp),
    )


def risk_thresholds() -> RiskThresholds:
    """Risk band limits from settings."""
    return RiskThresholds(tight_from=settings.RISK_TIGHT_FROM, unsafe_above=settings.RISK_UNSAFE_ABOVE)


def shelf_life(
    crop: Crop, district: District, hours_since_harvest: int, storage: str, now: datetime, forecasts: dict | None = None
) -> ShelfLifeResult:
    """
    Remaining shelf life from the district's hourly weather under one storage condition.

    `forecasts` maps district id to an already fetched forecast (see district_forecasts).
    """
    args = (district.division, float(district.latitude), float(district.longitude), hours_since_harvest, now)
    if forecasts is not None and district.pk in forecasts:
        series = hourly_series(*args, hourly=forecasts[district.pk])
    else:
        series = hourly_series(*args)
    offset = settings.STORAGE_CONDITION_OFFSETS[storage]
    result = estimate(crop_params(crop), series.temps, series.elapsed_hours, offset, risk_thresholds())
    return ShelfLifeResult(estimate=result, weather_source=series.source, offset=offset, temps=series.temps)



def hours_since(moment: datetime, now: datetime) -> int:
    """Whole hours from `moment` to `now`, never negative."""
    return max(0, int((now - moment) // timedelta(hours=1)))


def lot_shelf_life(lot: Lot, now: datetime, forecasts: dict | None = None) -> ShelfLifeResult:
    """Shelf life of a lot right now."""
    return shelf_life(lot.crop, lot.district, hours_since(lot.harvested_at, now), lot.storage_condition, now, forecasts)


def district_forecasts(districts) -> dict:
    """One forecast fetch (through the cache) per distinct district: {district id: forecast or None}."""
    return {d.pk: fetch_forecast(float(d.latitude), float(d.longitude)) for d in {d.pk: d for d in districts}.values()}


def rescue_plan(lot: Lot, options: Sequence[OptionInput], now: datetime) -> RescuePlan:
    """
    Evaluate up to three options for a lot with the engine.

    Life used so far comes from the lot's own storage condition. Each option
    then adds the life used during its travel or hold hours under the option's
    condition. The time left after the option assumes the produce is back in
    the lot's own condition (for example out of the vehicle at the market).
    A sell now option is required.
    """
    base = lot_shelf_life(lot, now)
    lot_offset = settings.STORAGE_CONDITION_OFFSETS[lot.storage_condition]
    return plan_from(crop_params(lot.crop), base, float(lot.quantity_kg), lot_offset, options)


def plan_from(
    params: CropParams, base: ShelfLifeResult, quantity: float, lot_offset: float, options: Sequence[OptionInput]
) -> RescuePlan:
    """Evaluate options against an existing shelf life result (shared by lots and the home page sample)."""
    est = base.estimate
    used_now = (est.used_pessimistic, est.used_optimistic)
    engine_options = [
        rescue.SaleOption(o.kind, o.price_per_kg, quantity, o.transport_cost, o.other_cost, o.hours) for o in options
    ]
    net_now = next(o.net for o in engine_options if o.kind == rescue.NOW)
    rows = []
    for entered, option in zip(options, engine_options):
        offset = settings.STORAGE_CONDITION_OFFSETS[entered.condition]
        during = life_used_during(params, base.temps, est.elapsed_hours, entered.hours, offset)
        result = rescue.evaluate(option, used_now, during, net_now, risk_thresholds())
        after = remaining_from(
            params, base.temps, est.elapsed_hours + entered.hours, (result.used_pessimistic, result.used_optimistic), lot_offset
        )
        rows.append(PlanRow(option=entered, result=result, remaining_after=after))
    return RescuePlan(rows=rows, recommendation=rescue.recommend([r.result for r in rows]), shelf_life=base)
