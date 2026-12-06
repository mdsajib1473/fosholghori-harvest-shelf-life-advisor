"""App configuration for apps.weather."""

from django.apps import AppConfig


class WeatherConfig(AppConfig):
    """Weather: Open-Meteo client and seasonal fallback (phase 2)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.weather"
