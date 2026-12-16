"""Background jobs for privacy: building data exports, and the nightly retention rules."""

import logging
from datetime import timedelta

from celery import shared_task
from django.db.models import Q
from django.utils import timezone

from apps.notifications.services import notify
from apps.privacy import services
from apps.privacy.models import DataExport
from apps.requests.machine import OPEN

log = logging.getLogger("sharing_excess.jobs")

# How long things are kept (see the privacy notice). Contact details in a handover are hidden 30 days after
# completion at read time (apps.requests.selectors) and wiped from the listing here.
NOTIFICATIONS_DAYS = 180
EXPIRED_PHOTOS_DAYS = 90
LISTING_CONTACT_DAYS = 30
AUDIT_DAYS = 2 * 365
CONTACT_MESSAGES_DAYS = 365


@shared_task(ignore_result=True)
def build_export(export_id: int) -> None:
    export = DataExport.objects.select_related("user").filter(pk=export_id).first()
    if export is None or export.status != DataExport.Status.PENDING:
        return
    try:
        services.build(export)
    except Exception:
        DataExport.objects.filter(pk=export.pk).update(status=DataExport.Status.FAILED)
        log.exception("data export failed", extra={"export": export.pk})
        return
    notify(export.user, "export_ready", "/settings/privacy/")


@shared_task(ignore_result=True)
def apply_retention() -> dict[str, int]:
    from apps.core.models import AuditLog
    from apps.events.models import EventSubscriber
    from apps.events.services import CONFIRM_DAYS
    from apps.listings.models import Listing, ListingImage
    from apps.notifications.models import Notification
    from apps.pages.models import ContactMessage
    from apps.requests.models import FoodRequest

    now = timezone.now()
    done: dict[str, int] = {}
    done["notifications"], _ = Notification.objects.filter(
        created_at__lt=now - timedelta(days=NOTIFICATIONS_DAYS)
    ).delete()

    old_photos = ListingImage.objects.filter(
        listing__status__in=[Listing.Status.EXPIRED, Listing.Status.CLOSED],
        listing__expires_at__lt=now - timedelta(days=EXPIRED_PHOTOS_DAYS),
    )
    count = 0
    for image in old_photos:
        image.image.delete(save=False)
        image.thumbnail.delete(save=False)
        image.delete()
        count += 1
    done["expired_listing_photos"] = count

    still_open = FoodRequest.objects.filter(status__in=OPEN).values("listing_id")
    recent = FoodRequest.objects.filter(completed_at__gte=now - timedelta(days=LISTING_CONTACT_DAYS)).values(
        "listing_id"
    )
    done["listing_contacts_wiped"] = (
        Listing.objects.filter(
            status__in=[Listing.Status.EXPIRED, Listing.Status.CLOSED, Listing.Status.SOLD_OUT],
            expires_at__lt=now - timedelta(days=LISTING_CONTACT_DAYS),
        )
        .exclude(pk__in=still_open)
        .exclude(pk__in=recent)
        .exclude(pickup_address="", contact_phone="")
        .update(pickup_address="", contact_phone="", pickup_point=None)
    )

    expired_exports = DataExport.objects.filter(expires_at__lt=now)
    for export in expired_exports:
        services.remove_export_file(export)
    done["data_exports"], _ = expired_exports.delete()
    done["audit_entries"], _ = AuditLog.objects.filter(created_at__lt=now - timedelta(days=AUDIT_DAYS)).delete()
    done["contact_messages"], _ = ContactMessage.objects.filter(
        created_at__lt=now - timedelta(days=CONTACT_MESSAGES_DAYS)
    ).delete()
    cutoff = now - timedelta(days=CONFIRM_DAYS)  # by then the confirmation link has stopped working
    done["unconfirmed_event_emails"], _ = EventSubscriber.objects.filter(
        Q(requested_at__lt=cutoff) | Q(requested_at__isnull=True, created_at__lt=cutoff), confirmed_at__isnull=True
    ).delete()
    log.info("retention", extra=done)
    return done
