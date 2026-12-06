"""Glue between Django models, the weather client and the pure engine."""

from dataclasses import dataclass
from datetime import datetime

from django.conf import settings

from apps.engine.shelf_life import CropParams, Estimate, RiskThresholds, estimate
from apps.weather.client import hourly_series

from .models import Crop, District


@dataclass(frozen=True)
class QuickResult:
    """Engine estimate plus the context the page shows with it."""

    estimate: Estimate
    weather_source: str
    offset: float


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


def quick_estimate(crop: Crop, district: District, hours_since_harvest: int, storage: str, now: datetime) -> QuickResult:
    """Remaining shelf life for the quick check page."""
    series = hourly_series(district.division, float(district.latitude), float(district.longitude), hours_since_harvest, now)
    offset = settings.STORAGE_CONDITION_OFFSETS[storage]
    result = estimate(crop_params(crop), series.temps, series.elapsed_hours, offset, risk_thresholds())
    return QuickResult(estimate=result, weather_source=series.source, offset=offset)
