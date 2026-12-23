"""Scheduled jobs for requests and listings (Celery beat; see CELERY_BEAT_SCHEDULE)."""

from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from apps.listings.services import format_quantity
from apps.notifications.handlers import display_name
from apps.notifications.services import notify
from apps.requests.models import FoodRequest
from apps.requests.services import expire_due_listings

S = FoodRequest.Status
ANSWER_AFTER = timedelta(hours=2)
PICKUP_WINDOW = timedelta(hours=1)


@shared_task(ignore_result=True)
def expire_listings() -> int:
    """Every 5 minutes: listings past their expiry leave the feed; unanswered requests give their food back."""
    return expire_due_listings()


@shared_task(ignore_result=True)
def answer_reminders() -> int:
    """Hourly: remind donors of requests waiting more than two hours (once per request)."""
    sent = 0
    due = FoodRequest.objects.filter(
        status=S.PENDING, answer_reminded_at__isnull=True, created_at__lte=timezone.now() - ANSWER_AFTER
    ).select_related("listing__donor", "recipient")
    for request in due:
        with transaction.atomic():
            if not FoodRequest.objects.filter(pk=request.pk, answer_reminded_at__isnull=True).update(
                answer_reminded_at=timezone.now()
            ):
                continue  # another worker got there first
            notify(
                request.listing.donor,
                "answer_reminder",
                f"/requests/{request.pk}/",
                who=display_name(request.recipient),
                qty=format_quantity(request.quantity),
                unit=request.listing.unit,
                food=request.listing.title,
                request_id=request.pk,
            )
        sent += 1
    return sent


@shared_task(ignore_result=True)
def pickup_reminders() -> int:
    """Every 5 minutes: accepted food that expires within the hour; remind the recipient once."""
    sent = 0
    due = FoodRequest.objects.filter(
        status=S.ACCEPTED,
        pickup_reminded_at__isnull=True,
        listing__expires_at__lte=timezone.now() + PICKUP_WINDOW,
        listing__expires_at__gt=timezone.now(),
    ).select_related("listing", "recipient")
    for request in due:
        with transaction.atomic():
            if not FoodRequest.objects.filter(pk=request.pk, pickup_reminded_at__isnull=True).update(
                pickup_reminded_at=timezone.now()
            ):
                continue
            notify(request.recipient, "pickup_reminder", f"/requests/{request.pk}/", food=request.listing.title)
        sent += 1
    return sent
