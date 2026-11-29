from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from apps.notifications.kinds import KINDS
from apps.notifications.models import Notification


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
