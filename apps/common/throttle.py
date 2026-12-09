"""Counters in the cache: per user hourly advice requests (rule 24) and failed logins per username."""

import hashlib

from django.core.cache import cache, caches
from django.utils import timezone

HOUR = 60 * 60


def hit(scope: str, user_id: int, limit: int) -> bool:
    """Count one request in the current clock hour. False when the user is over the limit."""
    key = f"fg:rate:{scope}:{user_id}:{timezone.now():%Y%m%d%H}"
    cache.add(key, 0, HOUR)
    try:
        count = cache.incr(key)
    except ValueError:  # expired between add and incr
        cache.set(key, 1, HOUR)
        count = 1
    return count <= limit


def _failure_key(scope: str, ident: str) -> str:
    """
    Cache key for failure counts: SHA-256 of the stripped, lowercased identifier, so
    Rahim and rahim share one count and no username can make an unsafe or overlong key.
    """
    digest = hashlib.sha256(ident.strip().lower().encode("utf-8")).hexdigest()
    return f"fg:fail:{scope}:{digest}"


def failures(scope: str, ident: str) -> int:
    """Failures counted in the current window (0 when none or expired), in the throttle cache table."""
    return caches["throttle"].get(_failure_key(scope, ident), 0)


def add_failure(scope: str, ident: str, window_seconds: int) -> None:
    """Count one failure; the window starts at the first failure and is not extended by later ones."""
    store = caches["throttle"]
    key = _failure_key(scope, ident)
    store.add(key, 0, window_seconds)
    try:
        store.incr(key)
    except ValueError:  # expired between add and incr
        store.set(key, 1, window_seconds)
