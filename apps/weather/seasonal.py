"""
Seasonal fallback: monthly mean air temperature per division.

The table lives in data/seasonal_temperature.json, built by the
build_seasonal_table command from the Open-Meteo Historical Weather API
(2015 to 2024 daily means at each division capital). Each district uses its
division's values.
"""

import json
from datetime import datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

from django.conf import settings

LOCAL_TZ = ZoneInfo("Asia/Dhaka")


@lru_cache(maxsize=1)
def table() -> dict:
    """Load the seasonal table file once."""
    with open(settings.SEASONAL_TABLE_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def monthly_mean(division: str, month: int) -> float:
    """Mean air temperature in C for a division and a calendar month (1 to 12)."""
    return float(table()["divisions"][division][month - 1])


def hourly(division: str, start: datetime, hours: int) -> list[float]:
    """Hourly series from `start` where each hour takes its local month's mean."""
    return [monthly_mean(division, (start + timedelta(hours=h)).astimezone(LOCAL_TZ).month) for h in range(hours)]
