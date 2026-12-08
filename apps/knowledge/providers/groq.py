"""
Groq chat completions over plain HTTP (no SDK): temperature 0, JSON object output.

On HTTP 429 the request is retried once after Retry-After seconds (2 when the
header is missing), but only if that wait is at most GROQ_RETRY_MAX_WAIT;
otherwise, or if the retry fails too, the chain moves to the next provider.
"""

import json
import time
import urllib.error
import urllib.request
from collections.abc import Sequence

from django.conf import settings

from .base import ProviderError, parse_json_object

DEFAULT_RETRY_WAIT = 2.0

# Indirection so tests can skip the real wait.
sleep = time.sleep


def retry_wait(error: urllib.error.HTTPError) -> float | None:
    """Seconds to wait before retrying a 429, or None when Retry-After is too long or unreadable."""
    header = error.headers.get("Retry-After") if error.headers else None
    try:
        wait = float(header) if header is not None else DEFAULT_RETRY_WAIT
    except ValueError:
        return None
    return wait if 0 <= wait <= settings.GROQ_RETRY_MAX_WAIT else None


class GroqProvider:
    """OpenAI compatible chat completions endpoint at Groq. Model and timeout from settings."""

    name = "groq"

    def __init__(self, model: str | None = None) -> None:
        """Read the key from settings; the model defaults to GROQ_MODEL."""
        self.api_key = settings.GROQ_API_KEY
        self.model = model or settings.GROQ_MODEL
        self.label = f"Groq ({self.model})"

    def _post(self, body: dict) -> dict:
        """One HTTP call. HTTPError is left to the caller so 429 can be retried."""
        request = urllib.request.Request(
            settings.GROQ_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json", "User-Agent": "FosholGhori"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=settings.GROQ_TIMEOUT) as response:  # noqa: S310
            return json.loads(response.read().decode("utf-8"))

    def complete_json(self, messages: Sequence[dict], language: str) -> dict:
        """POST the messages (one retry on 429) and parse the reply as a JSON object."""
        if not self.api_key:
            raise ProviderError("GROQ_API_KEY is not set")
        body = {
            "model": self.model,
            "messages": list(messages),
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "max_completion_tokens": settings.GROQ_MAX_TOKENS,
        }
        try:
            try:
                payload = self._post(body)
            except urllib.error.HTTPError as exc:
                wait = retry_wait(exc) if exc.code == 429 else None
                if wait is None:
                    raise
                sleep(wait)
                payload = self._post(body)
        except urllib.error.HTTPError as exc:
            raise ProviderError(f"Groq HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise ProviderError(f"Groq request failed: {type(exc).__name__}") from exc
        try:
            text = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("Groq reply has no message content") from exc
        return parse_json_object(text)
