"""App configuration for apps.common."""

from django.apps import AppConfig


class CommonConfig(AppConfig):
    """Common: cache, i18n, sanitizing, health check and shared templates."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.common"
