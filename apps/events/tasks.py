"""Scheduled jobs for events: a reminder an hour before and one at the start, once each per person."""

from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from apps.events.models import CommunityEvent, EventSignup
from apps.notifications.services import notify

HOUR = timedelta(hours=1)
LATE = timedelta(minutes=15)  # no "starting now" message for an event that started more than 15 minutes ago


@shared_task(ignore_result=True)
def event_reminders() -> int:
    now = timezone.now()
    sent = 0
    live = EventSignup.objects.filter(event__status=CommunityEvent.Status.PUBLISHED).select_related("event", "user")
    soon = live.filter(
        reminded_hour_at__isnull=True, event__starts_at__gt=now + timedelta(minutes=5), event__starts_at__lte=now + HOUR
    )
    starting = live.filter(reminded_start_at__isnull=True, event__starts_at__lte=now, event__starts_at__gt=now - LATE)
    for field, kind, rows in (
        ("reminded_hour_at", "event_reminder", soon),
        ("reminded_start_at", "event_starting", starting),
    ):
        for signup in rows:
            with transaction.atomic():
                claimed = EventSignup.objects.filter(pk=signup.pk, **{f"{field}__isnull": True}).update(**{field: now})
                if not claimed:
                    continue
                notify(
                    signup.user,
                    kind,
                    f"/events/{signup.event_id}/",
                    event=signup.event.title,
                    place=signup.event.location,
                )
            sent += 1
    return sent
