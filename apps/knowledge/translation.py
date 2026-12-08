"""
Bangla question to English for retrieval, through the same provider chain,
cached for TRANSLATION_CACHE_TTL. The documents are mostly English, so the
English text is what gets embedded; the answer still follows the question's language.
"""

from collections.abc import Sequence

from django.conf import settings

from apps.common import cache_service

from .ingest import bangla_ratio
from .prompts import translation_messages
from .providers.base import AllProvidersFailed, Provider, ProviderError, providers_in_order, run_chain


def _validate(reply: dict) -> dict:
    """An English string that is not still Bangla."""
    english = reply.get("english")
    if not isinstance(english, str) or not english.strip():
        raise ProviderError("translation is empty")
    if bangla_ratio(english) > 0.1:
        raise ProviderError("translation is not English")
    return {"english": " ".join(english.split())[:500]}


def translate_to_english(question: str, providers: Sequence[Provider] | None = None) -> str | None:
    """English text for the question, or None if every provider failed (nothing is cached then)."""

    def compute() -> str | None:
        """Ask the chain; None on total failure so the next request retries."""
        try:
            chain = providers if providers is not None else providers_in_order(groq_model=settings.GROQ_TRANSLATE_MODEL)
            reply, _ = run_chain(translation_messages(question), "en", _validate, chain)
        except AllProvidersFailed:
            return None
        return reply["english"]

    # The model is part of the key, so changing GROQ_TRANSLATE_MODEL does not reuse old translations.
    return cache_service.get_or_compute("translate", [settings.GROQ_TRANSLATE_MODEL, question], settings.TRANSLATION_CACHE_TTL, compute)
