"""A small fixed-window rate limit on the shared cache (Redis), for public forms such as reports and contact."""

from django.core.cache import cache


def client_ip(request) -> str:
    # Behind nginx the real address arrives in X-Forwarded-For; uvicorn's proxy headers handle that in production.
    return request.META.get("REMOTE_ADDR", "") or "unknown"


def allow(key: str, limit: int, seconds: int) -> bool:
    """True if this key may act again; counts the attempt."""
    full = f"rl:{key}"
    added = cache.add(full, 1, seconds)
    if added:
        return True
    try:
        count = cache.incr(full)
    except ValueError:  # expired between add and incr
        cache.set(full, 1, seconds)
        return True
    return count <= limit
