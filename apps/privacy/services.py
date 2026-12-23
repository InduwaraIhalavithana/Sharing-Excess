"""Privacy rights under Sri Lanka's PDPA: consent, access and portability (export), and erasure."""

import json
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.core.errors import DomainError, NotAllowed
from apps.core.services import audit
from apps.privacy.models import CONSENT_VERSION, Consent, DataExport

EXPORT_HOURS = 48
EXPORT_EVERY = timedelta(hours=1)  # one new export an hour is plenty, and keeps the worker free
EXPORT_STUCK = timedelta(minutes=10)  # a job lost by the queue must not leave someone waiting for the hour


# ---------- consent ----------


def current_consents(user: User) -> dict[str, Consent | None]:
    latest: dict[str, Consent | None] = dict.fromkeys(Consent.Purpose.values)
    for consent in Consent.objects.filter(user=user):  # newest first
        latest.setdefault(consent.purpose, None)
        if latest[consent.purpose] is None:
            latest[consent.purpose] = consent
    return latest


def latest_consent(user: Any, purpose: str) -> Consent | None:
    return Consent.objects.filter(user=user, purpose=purpose).first()


def has_consent(user: Any, purpose: str) -> bool:
    if not getattr(user, "is_authenticated", False):
        return False
    latest = Consent.objects.filter(user=user, purpose=purpose).first()
    return bool(latest and latest.granted)


@transaction.atomic
def set_consent(user: User, purpose: str, granted: bool) -> Consent:
    """Record a choice and apply it at once: withdrawing push removes every subscribed browser, withdrawing email
    alerts switches them off."""
    if purpose not in Consent.Purpose.values:
        raise DomainError(_("That is not something you can agree to here."))
    latest = Consent.objects.filter(user=user, purpose=purpose).first()
    if latest and latest.granted == granted and latest.version == CONSENT_VERSION:
        return latest
    consent = Consent.objects.create(user=user, purpose=purpose, granted=granted, version=CONSENT_VERSION)
    if purpose == Consent.Purpose.EMAIL_ALERTS and user.alert_email != granted:
        user.alert_email = granted
        user.save(update_fields=["alert_email"])
    if purpose == Consent.Purpose.PUSH and not granted:
        user.push_subscriptions.all().delete()  # type: ignore[attr-defined]
        if user.alert_push:
            user.alert_push = False
            user.save(update_fields=["alert_push"])
    return consent


# ---------- access and portability ----------


def request_export(user: User) -> DataExport:
    now = timezone.now()
    recent = DataExport.objects.filter(user=user, created_at__gte=now - EXPORT_EVERY).first()
    stuck = recent is not None and (
        recent.status == DataExport.Status.FAILED
        or (recent.status == DataExport.Status.PENDING and recent.created_at < now - EXPORT_STUCK)
    )
    if recent is not None and not stuck:
        return recent
    DataExport.objects.filter(user=user).exclude(status=DataExport.Status.READY).delete()  # replaced, not shown
    export = DataExport.objects.create(user=user)
    transaction.on_commit(lambda: _build_later(export.pk))
    return export


def _build_later(export_id: int) -> None:
    from apps.privacy.tasks import build_export

    build_export.delay(export_id)


def export_path(export: DataExport):
    return settings.PRIVATE_ROOT / "exports" / f"{export.token}.json"


def _when(value: Any) -> str | None:
    return value.isoformat() if value else None


def _account_data(user: User) -> dict[str, Any]:
    from apps.organisations.models import NgoProfile

    ngo = NgoProfile.objects.filter(user=user).first()
    return {
        "account": {
            "email": user.email,
            "name": user.name,
            "role": user.role,
            "phone": user.phone,
            "district": user.district.name if user.district else None,
            "language": user.language,
            "joined": _when(user.date_joined),
            "last_sign_in": _when(user.last_login),
            "photo": bool(user.avatar),
        },
        "organisation": {"name": ngo.org_name, "about": ngo.description, "status": ngo.status} if ngo else None,
        "alert_choices": {
            "districts": list(user.alert_districts.values_list("name", flat=True)),
            "food_types": user.alert_categories,
            "distance_km": user.alert_radius_km,
            "email": user.alert_email,
            "browser": user.alert_push,
        },
        "consents": [
            {"purpose": c.purpose, "agreed": c.granted, "version": c.version, "when": _when(c.created_at)}
            for c in Consent.objects.filter(user=user)
        ],
    }


def _food_data(user: User) -> dict[str, Any]:
    from apps.listings.models import Listing
    from apps.requests.models import FoodRequest

    return {
        "listings": [
            {
                "title": x.title,
                "description": x.description,
                "category": x.category,
                "quantity": str(x.quantity_total),
                "unit": x.unit,
                "district": x.district.name,
                "area": x.area,
                "pickup_address": x.pickup_address,
                "contact_phone": x.contact_phone,
                "expires_at": _when(x.expires_at),
                "status": x.status,
                "posted": _when(x.created_at),
            }
            for x in Listing.objects.filter(donor=user).select_related("district")
        ],
        "requests_made": [
            {
                "food": r.listing.title,
                "quantity": str(r.quantity),
                "status": r.status,
                "message": r.message,
                "donor": r.listing.donor.name,
                "requested": _when(r.created_at),
                "completed": _when(r.completed_at),
            }
            for r in FoodRequest.objects.filter(recipient=user).select_related("listing__donor")
        ],
        "requests_received": [
            {
                "food": r.listing.title,
                "quantity": str(r.quantity),
                "status": r.status,
                "from": r.recipient.name,
                "requested": _when(r.created_at),
            }
            for r in FoodRequest.objects.filter(listing__donor=user).select_related("listing", "recipient")
        ],
    }


def _opinions_data(user: User) -> dict[str, Any]:
    from apps.ratings.models import Rating
    from apps.reports.models import Report

    return {
        "ratings_given": [
            {"score": x.score, "comment": x.comment, "to": x.ratee.name, "when": _when(x.created_at)}
            for x in Rating.objects.filter(rater=user).select_related("ratee")
        ],
        "ratings_received": [
            {"score": x.score, "comment": x.comment, "from": x.rater.name, "when": _when(x.created_at)}
            for x in Rating.objects.filter(ratee=user).select_related("rater")
        ],
        "reports_made": [
            {
                "about": x.target_type,
                "record_number": x.target_id,
                "reason": x.reason,
                "status": x.status,
                "when": _when(x.created_at),
            }
            for x in Report.objects.filter(reporter=user)
        ],
    }


def _event_email_data(user: User) -> list[dict[str, Any]]:
    from allauth.account.models import EmailAddress

    from apps.events.models import EventSubscriber

    addresses = {user.email, *EmailAddress.objects.filter(user=user, verified=True).values_list("email", flat=True)}
    subscribed = EventSubscriber.objects.none()
    for address in addresses:
        subscribed = subscribed | EventSubscriber.objects.filter(email__iexact=address)
    return [{"email": s.email, "joined": _when(s.created_at), "confirmed": _when(s.confirmed_at)} for s in subscribed]


def _activity_data(user: User) -> dict[str, Any]:
    from apps.core.models import AuditLog
    from apps.events.models import CommunityEvent, EventSignup
    from apps.feedback.models import Feedback
    from apps.notifications.models import Notification, PushSubscription

    return {
        "audit_entries": [
            {
                "action": x.action,
                "record": x.target_repr,
                "details": x.detail,
                "by_me": x.actor_id == user.pk,
                "when": _when(x.created_at),
            }
            for x in AuditLog.objects.filter(Q(actor=user) | Q(target_type="accounts.user", target_id=str(user.pk)))
        ],
        "feedback": [
            {"message": x.comment, "stars": x.rating, "reply": x.admin_reply, "when": _when(x.created_at)}
            for x in Feedback.objects.filter(author=user)
        ],
        "events_organised": [
            {"title": e.title, "starts": _when(e.starts_at), "place": e.location, "status": e.status}
            for e in CommunityEvent.objects.filter(owner=user)
        ],
        "events_joined": [
            {"title": s.event.title, "starts": _when(s.event.starts_at)}
            for s in EventSignup.objects.filter(user=user).select_related("event")
        ],
        "notifications": [
            {"kind": n.kind, "details": n.params, "when": _when(n.created_at), "read": bool(n.read_at)}
            for n in Notification.objects.filter(user=user)
        ],
        "browsers_with_notifications": [
            {"browser": p.user_agent, "since": _when(p.created_at)} for p in PushSubscription.objects.filter(user=user)
        ],
    }


def collect(user: User) -> dict[str, Any]:
    """Everything Sharing Excess holds about this person. Other people appear only by name, never with their
    contact details."""
    data: dict[str, Any] = {"exported_at": timezone.now().isoformat(), "notice_version": CONSENT_VERSION}
    data.update(_account_data(user))
    data.update(_food_data(user))
    data.update(_opinions_data(user))
    data["event_email_subscription"] = _event_email_data(user)
    data.update(_activity_data(user))
    return data


def build(export: DataExport) -> DataExport:
    path = export_path(export)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(collect(export.user), ensure_ascii=False, indent=2), encoding="utf-8")
    now = timezone.now()
    export.status, export.path, export.ready_at = DataExport.Status.READY, str(path), now
    export.expires_at = now + timedelta(hours=EXPORT_HOURS)
    export.save(update_fields=["status", "path", "ready_at", "expires_at"])
    return export


def remove_export_file(export: DataExport) -> None:
    if export.path:
        from pathlib import Path

        Path(export.path).unlink(missing_ok=True)


# ---------- erasure ----------

ERASED_NAME = "Deleted member"
ERASED_EVENT = "Event removed"
EVENT_KINDS = ("event_cancelled", "event_changed", "event_reminder", "event_starting")
WHO_KINDS = ("request_created", "request_cancelled", "request_collected", "request_completed", "answer_reminder")


def _names_them(note: Any, request_id: int, names: set[str]) -> bool:
    """Whether this row, sent to the other party of that request, names the person who is leaving."""
    if "request_id" in note.params:
        return note.params["request_id"] == request_id
    # Rows written before they carried the request: a reminder's link has it, the others only have the name.
    if note.kind == "answer_reminder":
        return note.link == f"/requests/{request_id}/"
    return note.params.get("who") in names


def _forget_name_in_notifications(user: User, names: set[str]) -> None:
    """Other people's notifications name this person ("<who> requested your food") for 180 days. Only the
    other party of one of their requests is touched, and only in the rows about that request."""
    from apps.notifications.models import Notification
    from apps.requests.models import FoodRequest

    for request in FoodRequest.objects.filter(Q(recipient=user) | Q(listing__donor=user)).select_related("listing"):
        other_id = request.listing.donor_id if request.recipient_id == user.pk else request.recipient_id
        for note in Notification.objects.filter(user_id=other_id, kind__in=WHO_KINDS):
            if _names_them(note, request.pk, names):
                note.params = {**note.params, "who": ERASED_NAME}
                note.save(update_fields=["params"])


def _read_before_erasing(user: User) -> tuple[set[str], set[str], set[int], set[str]]:
    """What later steps still need once the records are gone: the names this person goes by, the titles of their
    events, who signed up to those events, and their email addresses. An address counts only once it was proved to
    be theirs."""
    from allauth.account.models import EmailAddress

    from apps.events.models import CommunityEvent, EventSignup
    from apps.organisations.models import NgoProfile

    ngo_profile = NgoProfile.objects.filter(user=user).first()
    names = {user.name, ngo_profile.org_name if ngo_profile else ""} - {""}
    event_titles = set(CommunityEvent.objects.filter(owner=user).values_list("title", flat=True))
    attendees = set(EventSignup.objects.filter(event__owner=user).values_list("user_id", flat=True))
    addresses = {user.email, *EmailAddress.objects.filter(user=user, verified=True).values_list("email", flat=True)}
    return names, event_titles, attendees, addresses


def _end_handovers(user: User) -> None:
    """Open requests, listings and events are ended, so nobody is left waiting on a deleted account."""
    from apps.events.models import CommunityEvent
    from apps.events.services import cancel_event
    from apps.listings.models import Listing
    from apps.requests.models import FoodRequest
    from apps.requests.services import change_status, close_listing

    S = FoodRequest.Status
    reason = str(_("The other person deleted their account."))
    for request in FoodRequest.objects.filter(recipient=user, status__in=[S.PENDING, S.ACCEPTED]):
        change_status(user, request.pk, S.CANCELLED, reason)
    for listing in Listing.objects.filter(donor=user).exclude(status=Listing.Status.CLOSED):
        close_listing(user, listing.pk, reason)
    for request in FoodRequest.objects.filter(listing__donor=user, status=S.ACCEPTED):
        change_status(user, request.pk, S.CANCELLED, reason)
    for event in CommunityEvent.objects.filter(owner=user, status=CommunityEvent.Status.PUBLISHED):
        cancel_event(user, event.pk)


def _forget_reasons(user: User) -> None:
    """A reason for declining or cancelling is typed text, and the recipient's notification repeats it. This runs
    before the open handovers are ended, so the reason those are given stays."""
    from apps.notifications.models import Notification
    from apps.requests.models import FoodRequest

    S = FoodRequest.Status
    theirs = FoodRequest.objects.filter(
        Q(listing__donor=user, status__in=[S.DECLINED, S.CANCELLED]) | Q(recipient=user, status=S.CANCELLED)
    ).exclude(decline_reason="")
    for request in theirs:
        for note in Notification.objects.filter(user_id=request.recipient_id, kind="request_declined"):
            # Rows written before they carried the request can only be matched by the words themselves.
            about_this = note.params.get("request_id", request.pk) == request.pk
            if about_this and note.params.get("reason") == request.decline_reason:
                note.params = {**note.params, "reason": ""}
                note.save(update_fields=["params"])
    theirs.update(decline_reason="")


def _wipe_own_words(user: User) -> None:
    """Photos, contact details and free text the person wrote. Ratings and reports stay, without the words."""
    from apps.events.models import CommunityEvent, EventImage, EventSignup
    from apps.feedback.models import Feedback
    from apps.listings.models import Listing, ListingImage
    from apps.ratings.models import Rating
    from apps.reports.models import Report
    from apps.requests.models import FoodRequest

    for image in ListingImage.objects.filter(listing__donor=user):
        image.image.delete(save=False)
        image.thumbnail.delete(save=False)
    ListingImage.objects.filter(listing__donor=user).delete()
    Listing.objects.filter(donor=user).update(pickup_address="", contact_phone="", pickup_point=None, description="")
    FoodRequest.objects.filter(recipient=user).update(message="")
    Rating.objects.filter(rater=user).update(comment="")
    Report.objects.filter(reporter=user).update(reporter=None)
    for fb in Feedback.objects.filter(author=user):
        if fb.image:
            fb.image.delete(save=False)
    Feedback.objects.filter(author=user).delete()
    EventSignup.objects.filter(user=user).delete()
    for photo in EventImage.objects.filter(event__owner=user):
        photo.image.delete(save=False)
    EventImage.objects.filter(event__owner=user).delete()
    # Cancelled events stay on the public site for history, so the person's own words go too.
    CommunityEvent.objects.filter(owner=user).update(
        title=ERASED_EVENT, description="", location="", point=None, contact_phone="", contact_email=""
    )


def _forget_events_in_notifications(attendees: set[int], event_titles: set[str]) -> None:
    from apps.notifications.models import Notification

    for note in Notification.objects.filter(
        kind__in=EVENT_KINDS, user_id__in=attendees
    ):  # attendees were told which event was cancelled
        if note.params.get("event") in event_titles:
            note.params = {**note.params, "event": ERASED_EVENT, **({"place": "-"} if "place" in note.params else {})}
            note.save(update_fields=["params"])


def _drop_account_records(user: User, addresses: set[str]) -> None:
    """Everything that only exists because of the account: event emails, notifications, consents, exports, sessions."""
    from allauth.account.models import EmailAddress

    from apps.events.models import EventSubscriber
    from apps.notifications.models import Notification, PushSubscription
    from apps.organisations.models import NgoProfile

    for address in addresses:
        EventSubscriber.objects.filter(email__iexact=address).delete()
    NgoProfile.objects.filter(user=user).update(org_name=ERASED_NAME, description="", status=NgoProfile.Status.REJECTED)
    Notification.objects.filter(user=user).delete()
    PushSubscription.objects.filter(user=user).delete()
    Consent.objects.filter(user=user).delete()
    for export in DataExport.objects.filter(user=user):
        remove_export_file(export)
    DataExport.objects.filter(user=user).delete()
    EmailAddress.objects.filter(user=user).delete()
    for session in Session.objects.all().iterator():
        if str(session.get_decoded().get("_auth_user_id")) == str(user.pk):
            session.delete()


def _anonymise(user: User) -> None:
    if user.avatar:
        user.avatar.delete(save=False)
    user.email = f"deleted-{user.pk}@deleted.invalid"
    user.name = ERASED_NAME
    user.phone = ""
    user.avatar = ""  # type: ignore[assignment]
    user.district = None
    user.alert_categories, user.alert_radius_km, user.alert_email, user.alert_push = [], None, False, False
    user.is_active = False
    user.set_unusable_password()
    user.save()
    user.alert_districts.clear()


@transaction.atomic
def erase_account(user: User) -> None:
    """Delete an account. Open handovers are ended first, so nobody is left holding food for a deleted account.
    Personal data is removed; ratings and reports stay for everyone else's history but point to an anonymous
    "Deleted member". The admin account cannot be deleted here. The order matters: read what is needed first,
    end handovers (which still need the records), then remove."""
    if user.is_admin or user.is_staff:
        raise NotAllowed(_("The admin account cannot be deleted here."))
    names, event_titles, attendees, addresses = _read_before_erasing(user)
    _forget_reasons(user)
    _end_handovers(user)
    _wipe_own_words(user)
    _forget_events_in_notifications(attendees, event_titles)
    _forget_name_in_notifications(user, names)
    _drop_account_records(user, addresses)
    _anonymise(user)
    audit(None, "user.erase", user)
