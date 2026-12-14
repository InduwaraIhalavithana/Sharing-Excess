import re
from typing import Any
from urllib.parse import urlsplit

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from apps.notifications.kinds import KINDS
from apps.notifications.models import Notification

# The push services of the browsers in use. The worker posts to the address a browser gives us, so any other address
# would let a signed-in person make our server send requests wherever they like.
PUSH_HOSTS = ("fcm.googleapis.com", "jmt17.google.com")  # Chrome and Android; some Chrome builds use the second
PUSH_HOST_ENDINGS = (".push.services.mozilla.com", ".push.apple.com", ".notify.windows.com")  # Firefox, Safari, Edge


def is_push_endpoint(url: Any) -> bool:
    # Spaces, control characters and backslashes are read differently by different URL libraries, so none are allowed.
    if not isinstance(url, str) or len(url) > 1000 or not url.startswith("https://"):
        return False
    if not url.isprintable() or " " in url or "\\" in url:
        return False
    netloc = urlsplit(url).netloc.lower()
    if not re.fullmatch(r"[a-z0-9.-]+(:443)?", netloc):  # no user name, no other port
        return False
    host = netloc.removesuffix(":443")
    return host in PUSH_HOSTS or host.endswith(PUSH_HOST_ENDINGS)


def notify(user: Any, kind: str, link: str = "", **params: Any) -> Notification:
    if kind not in KINDS:
        raise ValueError(f"unknown notification kind {kind}")
    notification = Notification.objects.create(user=user, kind=kind, link=link, params=params)
    # Email, browser push and the live bell happen in the background, after the change is saved.
    transaction.on_commit(lambda: _deliver(notification.pk))
    return notification


def _deliver(notification_id: int) -> None:
    from apps.notifications.tasks import deliver

    deliver.delay(notification_id)


def mark_read(user: Any, notification_id: int | None = None) -> int:
    """Mark one notification (or all, when no id is given) as read. Returns how many changed."""
    qs: QuerySet[Notification] = Notification.objects.filter(user=user, read_at__isnull=True)
    if notification_id is not None:
        qs = qs.filter(pk=notification_id)
    return qs.update(read_at=timezone.now())


def delete(user: Any, notification_id: int) -> None:
    Notification.objects.filter(user=user, pk=notification_id).delete()


def unread_count(user: Any) -> int:
    return Notification.objects.filter(user=user, read_at__isnull=True).count()
