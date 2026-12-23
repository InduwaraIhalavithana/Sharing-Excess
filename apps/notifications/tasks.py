"""Background jobs for notifications (Command pattern: each task is a small serialisable command, retried alone).

Nothing here runs inside a web request, so a slow mail server or push service never delays posting or requesting.
"""

import json
import logging
import smtplib
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.core import signing
from django.core.mail import EmailMultiAlternatives
from django.db.models import Count
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.translation import gettext

from apps.accounts.models import User
from apps.core.safe_input import one_line
from apps.events.models import CommunityEvent, EventSubscriber
from apps.events.services import CONFIRM_DAYS, confirm_token
from apps.listings.models import Listing
from apps.listings.services import format_quantity
from apps.notifications import alerts, live
from apps.notifications.kinds import EMAIL_KINDS, render
from apps.notifications.models import Notification, PushSubscription
from apps.notifications.services import is_push_endpoint, notify
from apps.requests.models import FoodRequest

log = logging.getLogger("sharing_excess.jobs")


def absolute(path: str, lang: str) -> str:
    return f"{settings.SITE_URL.rstrip('/')}/{lang}{path}" if path else f"{settings.SITE_URL.rstrip('/')}/{lang}/"


@shared_task(ignore_result=True)
def deliver(notification_id: int) -> None:
    """Live bell, then email and browser push if they apply."""
    n = Notification.objects.select_related("user").filter(pk=notification_id).first()
    if n is None:
        return
    user = n.user
    live.refresh_user(user)
    wants_email = n.kind in EMAIL_KINDS and (n.kind != "food_alert" or user.alert_email)
    if wants_email and user.is_active:
        lang = user.language or "en"
        with translation.override(lang):
            text = render(n.kind, n.params)
            if text.fallback:
                return  # a row that cannot be built is not worth an email (the bell is already refreshed)
            context = {
                "title": text.title,
                "body": text.body,
                "url": absolute(n.link, lang),
                "name": user.name,
                "settings_url": absolute("/settings/", lang),
            }
            send_email.delay(
                user.email,
                f"Sharing Excess · {text.title}",
                render_to_string("emails/notification.txt", context),
                render_to_string("emails/notification.html", context),
            )
    if PushSubscription.objects.filter(user=user).exists():
        send_push.delay(n.pk)


@shared_task(
    ignore_result=True,
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=30,
    retry_backoff_max=3600,
    max_retries=6,
)
def send_email(to: str, subject: str, text: str, html: str = "") -> None:
    message = EmailMultiAlternatives(one_line(subject), text, settings.DEFAULT_FROM_EMAIL, [to])
    if html:
        message.attach_alternative(html, "text/html")
    message.send()


@shared_task(ignore_result=True)
def send_push(notification_id: int) -> None:
    """Web Push to every browser the person subscribed. Push services answer 404/410 for subscriptions that are
    gone; those are removed so they are never tried again."""
    from pywebpush import WebPushException, webpush

    n = Notification.objects.select_related("user").filter(pk=notification_id).first()
    if n is None or not settings.VAPID_PRIVATE_KEY:
        return
    lang = n.user.language or "en"
    with translation.override(lang):
        text = render(n.kind, n.params)
    if text.fallback:
        return
    payload = json.dumps({"title": text.title, "body": text.body, "url": absolute(n.link, lang), "tag": n.kind})
    for sub in PushSubscription.objects.filter(user=n.user):
        if not is_push_endpoint(sub.endpoint):  # saved before the check existed
            log.warning("push skipped: unknown push service", extra={"subscription": sub.pk})
            continue
        try:
            webpush(
                subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
                data=payload,
                vapid_private_key=settings.VAPID_PRIVATE_KEY,
                vapid_claims={"sub": settings.VAPID_SUBJECT},
                ttl=3600,
                timeout=10,
            )
        except WebPushException as exc:
            status = getattr(exc.response, "status_code", None)
            if status in (404, 410):
                sub.delete()
            else:
                log.warning("push failed", extra={"status": status, "subscription": sub.pk})
        except (OSError, ValueError) as exc:  # unreachable service (requests errors are OSError) or unusable keys
            log.warning("push failed", extra={"error": type(exc).__name__, "subscription": sub.pk})
        else:
            PushSubscription.objects.filter(pk=sub.pk).update(last_used_at=timezone.now())


@shared_task(ignore_result=True)
def broadcast_stock(listing_id: int) -> None:
    listing = Listing.objects.filter(pk=listing_id).first()
    if listing is not None:
        live.refresh_stock(listing)


@shared_task(ignore_result=True)
def fan_out_alerts(listing_id: int) -> int:
    """A new listing: tell everyone whose alert choices match it (in-app, then email and push via deliver)."""
    listing = Listing.objects.select_related("district").filter(pk=listing_id).first()
    if listing is None or listing.status != Listing.Status.ACTIVE:
        return 0
    people = alerts.recipients_for(listing)
    for person in people:
        notify(
            person,
            "food_alert",
            reverse("listings:detail", args=[listing.pk])[3:],
            food=listing.title,
            qty=format_quantity(listing.quantity_available),
            unit=listing.unit,
            area=listing.area,
            district=listing.district.slug,
        )
    return len(people)


def unsubscribe_token(email: str) -> str:
    return signing.dumps(email, salt="event-unsubscribe")


@shared_task(ignore_result=True)
def send_subscription_confirmation(email: str, lang: str) -> None:
    """In the language of the page the address was typed into."""
    with translation.override(lang):
        url = absolute(reverse("events:confirm")[3:], lang) + "?t=" + confirm_token(email)
        context = {"url": url, "days": CONFIRM_DAYS, "LANGUAGE_CODE": lang}
        send_email.delay(
            email,
            f"Sharing Excess · {gettext('Confirm your event emails')}",
            render_to_string("emails/confirm_events.txt", context),
            render_to_string("emails/confirm_events.html", context),
        )


@shared_task(ignore_result=True)
def email_event_subscribers(event_id: int) -> int:
    """A new event: one email to every confirmed subscriber, in English with Sinhala and Tamil lines (they have no
    account, so no language choice), each with its own unsubscribe link."""
    event = CommunityEvent.objects.select_related("district", "owner__ngo_profile").filter(pk=event_id).first()
    if event is None or event.status != CommunityEvent.Status.PUBLISHED:
        return 0
    sent = 0
    for sub in EventSubscriber.objects.filter(confirmed_at__isnull=False).iterator():
        url = absolute(reverse("events:detail", args=[event.pk])[3:], "en")
        stop = absolute(reverse("events:unsubscribe")[3:], "en") + "?t=" + unsubscribe_token(sub.email)
        context = {"event": event, "url": url, "unsubscribe_url": stop}
        send_email.delay(
            sub.email,
            f"Sharing Excess · {event.title}",
            render_to_string("emails/new_event.txt", context),
            render_to_string("emails/new_event.html", context),
        )
        sent += 1
    return sent


@shared_task(ignore_result=True)
def weekly_digest() -> int:
    """Monday morning: donors who completed handovers last week hear how much they shared."""
    since = timezone.now() - timedelta(days=7)
    rows = (
        FoodRequest.objects.filter(status=FoodRequest.Status.COMPLETED, completed_at__gte=since)
        .values("listing__donor")
        .annotate(total=Count("pk"))
    )
    sent = 0
    for row in rows:
        donor = User.objects.filter(pk=row["listing__donor"], is_active=True, alert_email=True).first()
        if donor is None:
            continue
        lang = donor.language or "en"
        with translation.override(lang):
            context = {
                "name": donor.name,
                "total": row["total"],  # handovers, so bread and milk count as much as meals
                "url": absolute("/dashboard/", lang),
                "settings_url": absolute("/settings/", lang),
            }
            send_email.delay(
                donor.email,
                render_to_string("emails/digest_subject.txt", context).strip(),
                render_to_string("emails/digest.txt", context),
                render_to_string("emails/digest.html", context),
            )
        sent += 1
    return sent
