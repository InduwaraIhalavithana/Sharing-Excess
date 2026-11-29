"""Live updates over WebSockets (Channels + the HTMX ws extension). The server sends small HTML fragments whose
id matches an element on the page; HTMX swaps them in. Pages also poll, so a dropped connection loses nothing."""

from typing import Any

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import translation

LANGUAGES = [code for code, _name in settings.LANGUAGES]


def user_group(user_id: int) -> str:
    return f"user.{user_id}"


def dashboard_group(user_id: int) -> str:
    return f"user.{user_id}.dashboard"


def listing_group(listing_id: int, lang: str) -> str:
    return f"listing.{listing_id}.{lang}"


def _send(group: str, html: str) -> None:
    layer = get_channel_layer()
    if layer is not None:
        async_to_sync(layer.group_send)(group, {"type": "html", "html": html})


def refresh_user(user: Any) -> None:
    """The bell's count, and for donors the waiting requests (re-fetched by the page so its forms get a CSRF token)."""
    from apps.notifications.services import unread_count

    with translation.override(user.language or "en"):
        bell = render_to_string("notifications/_bell.html", {"unread": unread_count(user)})
        url = reverse("dashboard:home")
    _send(user_group(user.pk), bell)
    if user.role == "donor":
        # Only the open dashboard listens here. HTMX sends "HX-Target: incoming" with this request, so the
        # dashboard answers with just its list of waiting requests (with fresh CSRF tokens in its forms).
        _send(
            dashboard_group(user.pk), f'<div id="incoming" hx-get="{url}" hx-trigger="load" hx-swap="outerHTML"></div>'
        )


def refresh_stock(listing: Any) -> None:
    for lang in LANGUAGES:
        with translation.override(lang):
            html = render_to_string("listings/_stock.html", {"listing": listing})
        _send(listing_group(listing.pk, lang), html)
