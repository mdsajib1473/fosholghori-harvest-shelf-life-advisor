"""
The Hugging Face ZeroGPU Space, called with gradio_client and the owner's HF_TOKEN.

/answer uses the owner's daily ZeroGPU quota, which is why Groq goes first.
/embed runs on the Space CPU and does not touch the GPU quota.
"""

import json
import logging
from collections.abc import Sequence
from functools import lru_cache

from django.conf import settings

from .base import ProviderError, parse_json_object

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _client(space_id: str, token: str):
    """One gradio_client per process (connecting fetches the Space's API description)."""
    from gradio_client import Client

    return Client(space_id, token=token or None, verbose=False)


def call_space(api_name: str, *args: object) -> object:
    """Run one Space endpoint with the timeout from settings. Any failure raises ProviderError."""
    if not settings.HF_SPACE_ID:
        raise ProviderError("HF_SPACE_ID is not set")
    try:
        job = _client(settings.HF_SPACE_ID, settings.HF_TOKEN).submit(*args, api_name=api_name)
        return job.result(timeout=settings.SPACE_TIMEOUT)
    except ProviderError:
        raise
    except Exception as exc:  # noqa: BLE001 - asleep, quota spent, network, timeout: all fall back
        _client.cache_clear()
        detail = " ".join(str(exc).split())[:200]
        raise ProviderError(f"Space {api_name} failed: {type(exc).__name__}: {detail}") from exc


class SpaceProvider:
    """Qwen3.5 on the owner's ZeroGPU Space, thinking off, JSON parsed here."""

    name = "space"
    label = "FosholGhori model on Hugging Face (Qwen3.5)"

    def complete_json(self, messages: Sequence[dict], language: str) -> dict:
        """Call /answer and parse its text as a JSON object."""
        text = call_space("/answer", json.dumps(list(messages), ensure_ascii=False), language)
        if not isinstance(text, str):
            raise ProviderError("Space /answer returned no text")
        return parse_json_object(text)
