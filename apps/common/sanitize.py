"""Helpers that turn untrusted user text into plain, bounded text."""

import re
import unicodedata

from django.utils.html import strip_tags

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_text(value: str | None, max_length: int = 1000) -> str:
    """
    Strip HTML tags and control characters, normalize Unicode to NFC,
    collapse whitespace and cut to max_length characters.
    """
    if not value:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = strip_tags(text)
    text = _CONTROL.sub("", text)
    text = " ".join(text.split())
    return text[:max_length]
