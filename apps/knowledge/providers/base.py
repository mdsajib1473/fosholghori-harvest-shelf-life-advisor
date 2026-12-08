"""
Provider interface and the provider chain (ARCHITECTURE section 8).

A provider takes chat messages and returns a parsed JSON object. Any failure
(network, timeout, quota, missing configuration, malformed JSON) raises
ProviderError, and the chain moves on to the next provider in PROVIDER_ORDER.
"""

import json
import logging
import re
from collections.abc import Callable, Sequence
from typing import Protocol

from django.conf import settings

logger = logging.getLogger(__name__)


class ProviderError(Exception):
    """A provider could not produce a usable reply."""


class AllProvidersFailed(Exception):
    """Every provider in the chain failed or was rejected."""


class Provider(Protocol):
    """Chat completion returning one JSON object."""

    name: str
    label: str

    def complete_json(self, messages: Sequence[dict], language: str) -> dict:
        """Return the reply parsed as a JSON object, or raise ProviderError."""


JSON_OBJECT = re.compile(r"\{.*\}", re.S)


def parse_json_object(text: str) -> dict:
    """The first JSON object in a reply (models sometimes wrap it in prose or fences)."""
    match = JSON_OBJECT.search(text or "")
    if not match:
        raise ProviderError("reply has no JSON object")
    try:
        value = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise ProviderError("reply JSON is malformed") from exc
    if not isinstance(value, dict):
        raise ProviderError("reply JSON is not an object")
    return value


def providers_in_order(groq_model: str | None = None) -> list[Provider]:
    """Providers named in PROVIDER_ORDER, unknown names skipped. groq_model overrides GROQ_MODEL."""
    from .groq import GroqProvider
    from .space import SpaceProvider

    known = {"groq": lambda: GroqProvider(groq_model), "space": SpaceProvider}
    return [known[name]() for name in settings.PROVIDER_ORDER if name in known]


def run_chain(
    messages: Sequence[dict],
    language: str,
    validate: Callable[[dict], dict] | None = None,
    providers: Sequence[Provider] | None = None,
) -> tuple[dict, Provider]:
    """
    Ask each provider in turn. `validate` may reject a reply by raising
    ProviderError (bad citations, wrong language); that counts as a failure.
    Returns the first accepted reply and the provider that gave it.
    """
    for provider in providers if providers is not None else providers_in_order():
        try:
            reply = provider.complete_json(messages, language)
            return (validate(reply) if validate else reply), provider
        except ProviderError as exc:
            logger.warning("Provider %s failed, trying the next one: %s", provider.name, exc)
    raise AllProvidersFailed("no provider gave a usable reply")
