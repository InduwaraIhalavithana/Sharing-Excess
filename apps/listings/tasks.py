"""Nightly self-check: for every listing (closed and expired ones too), available + held must equal the total.
A drift is a bug: it is logged as an error (which reaches Sentry) rather than silently "fixed"."""

import logging

from celery import shared_task
from django.db.models import Q, Sum

from apps.listings.models import Listing
from apps.requests.machine import HOLDING

log = logging.getLogger("sharing_excess.jobs")


@shared_task(ignore_result=True)
def stock_self_check() -> int:
    drifted = 0
    rows = Listing.objects.annotate(held=Sum("requests__quantity", filter=Q(requests__status__in=HOLDING)))
    for listing in rows.iterator():
        held = listing.held or 0
        if listing.quantity_available + held != listing.quantity_total:
            drifted += 1
            log.error(
                "stock drift",
                extra={
                    "listing": listing.pk,
                    "available": str(listing.quantity_available),
                    "held": str(held),
                    "total": str(listing.quantity_total),
                },
            )
    return drifted
