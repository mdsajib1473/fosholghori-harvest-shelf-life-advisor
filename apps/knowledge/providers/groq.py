"""Groq chat completions over plain HTTP (no SDK): temperature 0, JSON object output."""

import json
import urllib.error
import urllib.request
from collections.abc import Sequence

from django.conf import settings

from .base import ProviderError, parse_json_object


class GroqProvider:
    """OpenAI compatible chat completions endpoint at Groq. Model and timeout from settings."""

    name = "groq"

    def __init__(self) -> None:
        """Read the key and model from settings."""
        self.api_key = settings.GROQ_API_KEY
        self.model = settings.GROQ_MODEL
        self.label = f"Groq ({self.model})"

    def complete_json(self, messages: Sequence[dict], language: str) -> dict:
        """POST the messages and parse the reply as a JSON object."""
        if not self.api_key:
            raise ProviderError("GROQ_API_KEY is not set")
        body = {
            "model": self.model,
            "messages": list(messages),
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "max_completion_tokens": settings.GROQ_MAX_TOKENS,
        }
        request = urllib.request.Request(
            settings.GROQ_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json", "User-Agent": "FosholGhori"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=settings.GROQ_TIMEOUT) as response:  # noqa: S310
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise ProviderError(f"Groq HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise ProviderError(f"Groq request failed: {type(exc).__name__}") from exc
        try:
            text = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("Groq reply has no message content") from exc
        return parse_json_object(text)
