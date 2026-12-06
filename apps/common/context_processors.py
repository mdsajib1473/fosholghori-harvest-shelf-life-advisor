"""Template context shared by every page."""

from django.http import HttpRequest

from .i18n import get_lang


def language(request: HttpRequest) -> dict[str, str]:
    """Expose the interface language as `lang` and the toggle target as `other_lang`."""
    lang = get_lang(request)
    return {"lang": lang, "other_lang": "en" if lang == "bn" else "bn"}
