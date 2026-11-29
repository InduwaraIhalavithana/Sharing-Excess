"""Daily clean-up: old idempotency keys, accounts never confirmed, long-read notifications."""

import logging
from datetime import timedelta

from allauth.account.models import EmailAddress
from celery import shared_task
from django.utils import timezone

from apps.accounts.models import User
from apps.core.models import IdempotencyKey
from apps.notifications.models import Notification

log = logging.getLogger("sharing_excess.jobs")
UNCONFIRMED_DAYS = 7
READ_NOTIFICATIONS_DAYS = 180


@shared_task(ignore_result=True)
def daily_cleanup() -> dict[str, int]:
    now = timezone.now()
    keys, _ = IdempotencyKey.objects.filter(created_at__lt=now - timedelta(hours=24)).delete()
    confirmed = EmailAddress.objects.filter(verified=True).values("user_id")
    stale = (
        User.objects.filter(
            date_joined__lt=now - timedelta(days=UNCONFIRMED_DAYS), last_login__isnull=True, is_staff=False
        )
        .exclude(role=User.Role.ADMIN)
        .exclude(pk__in=confirmed)
    )
    accounts = stale.count()
    stale.delete()
    notes, _ = Notification.objects.filter(read_at__lt=now - timedelta(days=READ_NOTIFICATIONS_DAYS)).delete()
    result = {"idempotency_keys": keys, "unconfirmed_accounts": accounts, "old_notifications": notes}
    log.info("daily cleanup", extra=result)
    return result
