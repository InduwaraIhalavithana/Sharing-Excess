"""Rendered food cards are cached for a short time (plan §12). Every change to what the feed shows (a hold, a
release, a new or closed listing, an edit, an expiry, a photo) bumps one version number, so a cached page is
never older than the last stock change; the time limit only covers food that simply expires."""

from typing import Any

from django.core.cache import cache

from apps.core.events import subscribe

VERSION_KEY = "feed:version"
CARDS_SECONDS = 30


def feed_version() -> int:
    return int(cache.get_or_set(VERSION_KEY, 1, timeout=None) or 1)


def bump_feed() -> None:
    try:
        cache.incr(VERSION_KEY)
    except ValueError:  # not set yet (or Redis was emptied)
        cache.set(VERSION_KEY, 2, timeout=None)


@subscribe("stock_changed")
@subscribe("listing_created")
@subscribe("listing_removed")
@subscribe("listing_changed")
def on_feed_change(**_: Any) -> None:
    bump_feed()
