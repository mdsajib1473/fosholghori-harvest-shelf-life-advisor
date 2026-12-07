"""
Single entry point for cached external calls.

Wraps Django's DatabaseCache. Keys are SHA-256 over normalized parts, so long
or non ASCII inputs (Bangla questions) are safe as cache keys.
"""

import hashlib
from collections.abc import Callable, Iterable
from typing import Any

from django.core.cache import cache


def normalize_part(part: Any) -> str:
    """Lowercase, trim and collapse whitespace in one key part."""
    return " ".join(str(part).strip().lower().split())


def make_key(namespace: str, parts: Iterable[Any]) -> str:
    """Build a cache key: the namespace plus a SHA-256 of the normalized parts."""
    joined = "\x1f".join(normalize_part(p) for p in parts)
    digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()
    return f"fg:{namespace}:{digest}"


def get_or_compute(namespace: str, parts: Iterable[Any], ttl_seconds: int, compute: Callable[[], Any]) -> Any:
    """
    Return the cached value for the key, or call compute() and cache its result.

    A result of None is not cached, so a failed call is retried next time.
    """
    key = make_key(namespace, parts)
    value = cache.get(key)
    if value is not None:
        return value
    value = compute()
    if value is not None:
        cache.set(key, value, ttl_seconds)
    return value


def get_cached(namespace: str, parts: Iterable[Any]) -> Any:
    """The cached value for the key, or None."""
    return cache.get(make_key(namespace, parts))


def set_cached(namespace: str, parts: Iterable[Any], ttl_seconds: int, value: Any) -> None:
    """Store a value under the key (None is never stored)."""
    if value is not None:
        cache.set(make_key(namespace, parts), value, ttl_seconds)
