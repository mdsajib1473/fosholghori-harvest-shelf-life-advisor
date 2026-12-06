"""App configuration for apps.knowledge."""

from django.apps import AppConfig


class KnowledgeConfig(AppConfig):
    """Knowledge: documents, retrieval and cited advice (phases 4 and 5)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.knowledge"
