"""App configuration for apps.accounts."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Accounts: custom user with farmer and buyer roles."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
