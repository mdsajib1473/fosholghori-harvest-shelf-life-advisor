"""Build data/seasonal_temperature.json from the Open-Meteo Historical Weather API."""

import json
from collections import defaultdict
from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.lots.models import District
from apps.weather.client import get_json

START = date(2015, 1, 1)
END = date(2024, 12, 31)


class Command(BaseCommand):
    """Fetch 2015 to 2024 daily mean temperatures at the eight division capitals and average by month."""

    help = "Rebuild the seasonal fallback table (one network call per division)."

    def handle(self, *args: object, **options: object) -> None:
        """Compute monthly means per division and write the JSON file with its source."""
        divisions = {}
        coordinates = {}
        for division in District.Division.values:
            capital = District.objects.get(name_en=division)
            params = {
                "latitude": f"{capital.latitude:.4f}",
                "longitude": f"{capital.longitude:.4f}",
                "start_date": START.isoformat(),
                "end_date": END.isoformat(),
                "daily": "temperature_2m_mean",
                "timezone": "Asia/Dhaka",
            }
            daily = get_json(settings.OPEN_METEO_ARCHIVE_URL, params)["daily"]
            by_month = defaultdict(list)
            for day, temp in zip(daily["time"], daily["temperature_2m_mean"]):
                if temp is not None:
                    by_month[int(day[5:7])].append(temp)
            divisions[division] = [round(sum(by_month[m]) / len(by_month[m]), 1) for m in range(1, 13)]
            coordinates[division] = [float(capital.latitude), float(capital.longitude)]
            self.stdout.write(f"{division}: {divisions[division]}")
        payload = {
            "description": "Monthly mean air temperature (C) per division, January to December. "
            "Mean of daily temperature_2m_mean at the division capital, 2015-01-01 to 2024-12-31.",
            "source": "Open-Meteo Historical Weather API (ERA5 reanalysis, Copernicus Climate Change Service)",
            "source_url": settings.OPEN_METEO_ARCHIVE_URL,
            "licence": "CC BY 4.0, https://open-meteo.com/en/licence. Values are derived (averaged) from the source.",
            "period": [START.isoformat(), END.isoformat()],
            "capitals": coordinates,
            "divisions": divisions,
        }
        settings.SEASONAL_TABLE_PATH.parent.mkdir(parents=True, exist_ok=True)
        settings.SEASONAL_TABLE_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Wrote {settings.SEASONAL_TABLE_PATH}"))
