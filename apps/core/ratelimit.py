"""A small fixed-window rate limit on the shared cache (Redis), for public forms such as reports and contact."""

from allauth.account.adapter import get_adapter
from django.core.cache import cache


def client_ip(request) -> str:
    """The visitor's address, found the same way as for allauth's sign-in limits: behind nginx it is the last
    X-Forwarded-For entry (ALLAUTH_TRUSTED_PROXY_COUNT in prod.py), otherwise REMOTE_ADDR."""
    return get_adapter().get_client_ip(request)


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
