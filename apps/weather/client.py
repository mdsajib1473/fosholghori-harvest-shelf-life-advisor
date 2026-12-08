"""
Open-Meteo client: hourly air temperature for a district, with a seasonal fallback.

Every call goes through the cache service (1 hour TTL). If Open-Meteo fails,
times out or returns data that does not cover the lot, the division's monthly
mean temperature from the seasonal table is used and labelled as fallback.
"""

import json
import logging
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from django.conf import settings

from apps.common import cache_service

from . import seasonal

logger = logging.getLogger(__name__)

FORECAST = "forecast"
SEASONAL = "seasonal"


@dataclass(frozen=True)
class HourlySeries:
    """Hourly air temperatures from the harvest hour onward. Index elapsed_hours is now."""

    temps: list[float]
    elapsed_hours: int
    source: str


def get_json(url: str, params: dict) -> dict:
    """GET a JSON document with the timeout from settings. Raises on any failure."""
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(f"{url}?{query}", headers={"User-Agent": "FosholGhori"})
    with urllib.request.urlopen(request, timeout=settings.OPEN_METEO_TIMEOUT) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def fetch_forecast(latitude: float, longitude: float) -> dict | None:
    """
    Hourly temperature_2m in UTC for past_days plus forecast_days, cached for one hour.

    Returns {"time": [...], "temperature_2m": [...]} or None on failure (not cached).
    """
    params = {
        "latitude": f"{latitude:.4f}",
        "longitude": f"{longitude:.4f}",
        "hourly": "temperature_2m",
        "past_days": settings.WEATHER_PAST_DAYS,
        "forecast_days": settings.WEATHER_FORECAST_DAYS,
        "timezone": "GMT",
    }

    def compute() -> dict | None:
        """Call Open-Meteo and keep only the hourly block."""
        try:
            hourly = get_json(settings.OPEN_METEO_FORECAST_URL, params)["hourly"]
            return {"time": list(hourly["time"]), "temperature_2m": list(hourly["temperature_2m"])}
        except Exception as exc:  # noqa: BLE001 - any failure means fallback
            logger.warning("Open-Meteo forecast failed, using seasonal fallback: %s", type(exc).__name__)
            return None

    return cache_service.get_or_compute("openmeteo", sorted(params.items()), settings.WEATHER_CACHE_TTL, compute)


def floor_hour(moment: datetime) -> datetime:
    """Round an aware datetime down to the whole hour in UTC."""
    return moment.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)


def series_from_forecast(hourly: dict, now: datetime, elapsed_hours: int) -> list[float] | None:
    """
    Slice the forecast from the harvest hour onward.

    None when the data does not reach back to the harvest hour or has gaps there.
    """
    start = floor_hour(now) - timedelta(hours=elapsed_hours)
    stamp = start.strftime("%Y-%m-%dT%H:%M")
    try:
        index = hourly["time"].index(stamp)
    except ValueError:
        return None
    temps = hourly["temperature_2m"][index:]
    if len(temps) <= elapsed_hours or any(t is None for t in temps):
        return None
    return [float(t) for t in temps]


FETCH = object()


def hourly_series(
    division: str, latitude: float, longitude: float, elapsed_hours: int, now: datetime, hourly: dict | None | object = FETCH
) -> HourlySeries:
    """
    Forecast series for the lot, or the seasonal fallback if the forecast is unusable.

    Pass `hourly` (the result of fetch_forecast, possibly None) when the caller
    already fetched the district's forecast, so a page with many lots fetches
    each district once.
    """
    if hourly is FETCH:
        hourly = fetch_forecast(latitude, longitude)
    temps = series_from_forecast(hourly, now, elapsed_hours) if hourly else None
    if temps is not None:
        return HourlySeries(temps=temps, elapsed_hours=elapsed_hours, source=FORECAST)
    if hourly:
        logger.warning("Open-Meteo forecast did not cover the lot, using seasonal fallback")
    hours = elapsed_hours + settings.WEATHER_FORECAST_DAYS * 24
    start = floor_hour(now) - timedelta(hours=elapsed_hours)
    return HourlySeries(temps=seasonal.hourly(division, start, hours), elapsed_hours=elapsed_hours, source=SEASONAL)
