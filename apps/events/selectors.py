from datetime import datetime, timedelta

from django.db.models import Count, F, Q, QuerySet
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.events.models import CommunityEvent

# An event without an end time counts as running for this long after it starts ("Happening now").
DEFAULT_LENGTH = timedelta(hours=3)


def upcoming(now: datetime | None = None) -> QuerySet[CommunityEvent]:
    """Published events that have not finished yet, soonest first, with how many people joined."""
    now = now or timezone.now()
    return (
        CommunityEvent.objects.filter(status=CommunityEvent.Status.PUBLISHED)
        .annotate(finish=Coalesce("ends_at", "starts_at"), going=Count("signups"))
        .filter(finish__gte=now)
        .select_related("district", "owner")
        .order_by("starts_at", "pk")
    )


def happening_now(now: datetime | None = None) -> QuerySet[CommunityEvent]:
    now = now or timezone.now()
    return (
        CommunityEvent.objects.filter(status=CommunityEvent.Status.PUBLISHED, starts_at__lte=now)
        .filter(Q(ends_at__gte=now) | Q(ends_at__isnull=True, starts_at__gte=now - DEFAULT_LENGTH))
        .order_by("starts_at")
    )


def places_left(event: CommunityEvent) -> int | None:
    if event.capacity is None:
        return None
    return max(0, event.capacity - event.signups.count())  # type: ignore[attr-defined]


def attendees(event: CommunityEvent) -> QuerySet:
    return event.signups.select_related("user").order_by(F("created_at").asc())  # type: ignore[attr-defined]
