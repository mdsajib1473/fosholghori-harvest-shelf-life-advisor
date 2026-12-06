"""App configuration for apps.lots."""

from django.apps import AppConfig


class LotsConfig(AppConfig):
    """Lots: districts, crops and harvested lots."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.lots"
