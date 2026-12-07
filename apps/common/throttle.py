"""Per user hourly counters in the cache (rate limit for advice requests, rule 24)."""

from django.core.cache import cache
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
