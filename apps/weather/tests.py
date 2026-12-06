"""Weather tests with mocked HTTP: forecast path, fallback on failure, caching, seasonal table."""

from datetime import datetime, timedelta, timezone
from unittest import mock

from django.core.cache import cache
from django.test import TestCase

from apps.lots.models import District
from apps.weather import client, seasonal

NOW = datetime(2026, 12, 7, 9, 30, tzinfo=timezone.utc)


def forecast_payload(start: datetime, hours: int, temp: float = 24.0) -> dict:
    """Open-Meteo style hourly block starting at `start` (UTC)."""
    return {
        "hourly": {
            "time": [(start + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(hours)],
            "temperature_2m": [temp] * hours,
        }
    }


class ForecastTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_forecast_used_when_available(self):
        start = datetime(2026, 12, 4, 0, 0, tzinfo=timezone.utc)
        with mock.patch.object(client, "get_json", return_value=forecast_payload(start, 240)):
            series = client.hourly_series("Dhaka", 23.81, 90.41, 6, NOW)
        self.assertEqual(series.source, client.FORECAST)
        self.assertEqual(series.elapsed_hours, 6)
        # harvest hour is 03:00 UTC on 7 Dec, 75 hours after the start of the data
        self.assertEqual(len(series.temps), 240 - 75)

    def test_failure_falls_back_to_seasonal(self):
        with mock.patch.object(client, "get_json", side_effect=TimeoutError):
            series = client.hourly_series("Dhaka", 23.81, 90.41, 6, NOW)
        self.assertEqual(series.source, client.SEASONAL)
        self.assertEqual(series.temps[0], seasonal.monthly_mean("Dhaka", 12))
        self.assertEqual(len(series.temps), 6 + 7 * 24)

    def test_malformed_reply_falls_back(self):
        with mock.patch.object(client, "get_json", return_value={"error": True}):
            self.assertEqual(client.hourly_series("Dhaka", 23.81, 90.41, 6, NOW).source, client.SEASONAL)

    def test_data_not_covering_harvest_falls_back(self):
        start = datetime(2026, 12, 7, 6, 0, tzinfo=timezone.utc)
        with mock.patch.object(client, "get_json", return_value=forecast_payload(start, 100)):
            self.assertEqual(client.hourly_series("Dhaka", 23.81, 90.41, 6, NOW).source, client.SEASONAL)

    def test_failure_not_cached_success_cached(self):
        start = datetime(2026, 12, 4, 0, 0, tzinfo=timezone.utc)
        with mock.patch.object(client, "get_json", side_effect=OSError) as failing:
            client.fetch_forecast(23.81, 90.41)
            client.fetch_forecast(23.81, 90.41)
        self.assertEqual(failing.call_count, 2)
        with mock.patch.object(client, "get_json", return_value=forecast_payload(start, 240)) as working:
            client.fetch_forecast(23.81, 90.41)
            client.fetch_forecast(23.81, 90.41)
        self.assertEqual(working.call_count, 1)

    def test_request_parameters(self):
        with mock.patch.object(client, "get_json", side_effect=OSError) as call:
            client.fetch_forecast(23.81, 90.41)
        params = call.call_args.args[1]
        self.assertEqual(params["hourly"], "temperature_2m")
        self.assertEqual(params["past_days"], 3)
        self.assertEqual(params["forecast_days"], 7)


class SeasonalTableTests(TestCase):
    def test_every_division_has_twelve_months(self):
        data = seasonal.table()
        self.assertEqual(set(data["divisions"]), set(District.Division.values))
        for division, months in data["divisions"].items():
            self.assertEqual(len(months), 12, division)
            self.assertTrue(all(10 <= m <= 35 for m in months), division)
        self.assertIn("archive-api.open-meteo.com", data["source_url"])

    def test_month_follows_local_time(self):
        # 31 Dec 20:00 UTC is already 1 Jan in Dhaka
        start = datetime(2026, 12, 31, 20, 0, tzinfo=timezone.utc)
        temps = seasonal.hourly("Sylhet", start, 2)
        self.assertEqual(temps[0], seasonal.monthly_mean("Sylhet", 1))
