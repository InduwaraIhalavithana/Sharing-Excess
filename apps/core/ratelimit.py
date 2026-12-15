"""A small fixed-window rate limit on the shared cache (Redis), for public forms such as reports and contact."""

import ipaddress

from allauth.account.adapter import get_adapter
from django.core.cache import cache


def mask_ip(address: str) -> str:
    """An IPv6 visitor gets a whole /64 (the size of one home or phone network) to move around in, so changing
    address does not give a new quota; allauth's own limits already count it that way. IPv4 is kept as it is."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address[:64]
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return str(ip.ipv4_mapped)
        return str(ipaddress.ip_network(f"{ip}/64", strict=False))
    return str(ip)


def client_ip(request) -> str:
    """The visitor's address, found the same way as for allauth's sign-in limits: behind nginx it is the last
    X-Forwarded-For entry (ALLAUTH_TRUSTED_PROXY_COUNT in prod.py), otherwise REMOTE_ADDR. IPv6 is masked to /64."""
    return mask_ip(get_adapter().get_client_ip(request))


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
