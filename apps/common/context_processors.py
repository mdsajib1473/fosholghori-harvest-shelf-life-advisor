"""Template context shared by every page."""

from django.conf import settings
from django.http import HttpRequest

from .home_media import all_credits
from .i18n import get_lang


def language(request: HttpRequest) -> dict[str, object]:
    """Expose `lang`, the toggle target `other_lang`, and the `sources` links and `photo_credits` used in the footer."""
    lang = get_lang(request)
    return {
        "lang": lang,
        "other_lang": "en" if lang == "bn" else "bn",
        "sources": settings.SOURCE_LINKS,
        "photo_credits": all_credits(),
    }
