from dataclasses import dataclass
from datetime import datetime, timedelta

from django.core import signing
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.accounts.selectors import is_active_member
from apps.core.errors import DomainError, NotAllowed, NotFound
from apps.core.events import emit
from apps.core.images import to_webp
from apps.core.services import audit
from apps.events.models import MAX_EVENT_IMAGES, CommunityEvent, EventImage, EventSignup, EventSubscriber
from apps.geo.models import District
from apps.organisations.selectors import is_approved_ngo


@dataclass
class EventInput:
    title: str
    type: str
    district: District
    location: str
    starts_at: datetime
    ends_at: datetime | None = None
    capacity: int | None = None
    description: str = ""
    contact_phone: str = ""
    contact_email: str = ""


def _ensure_organiser(user: User) -> None:
    if user.role != User.Role.NGO:
        raise NotAllowed(_("Only NGO accounts can do this."))
    if not is_active_member(user) or not is_approved_ngo(user):
        raise NotAllowed(_("Your organisation is waiting for admin approval."))


def _validate(data: EventInput, *, going: int = 0, start_changed: bool = True) -> None:
    if not data.title.strip():
        raise DomainError(_("Give the event a title."))
    if data.type not in CommunityEvent.Type.values:
        raise DomainError(_("Choose an event type."))
    if start_changed and data.starts_at <= timezone.now():
        raise DomainError(_("The event must start in the future."))
    if data.ends_at and data.ends_at <= data.starts_at:
        raise DomainError(_("The event must end after it starts."))
    if data.capacity is not None:
        if data.capacity < 1:
            raise DomainError(_("Places must be at least 1."))
        if data.capacity < going:
            raise DomainError(
                _("%(count)s people have already joined, so places cannot be fewer than that.") % {"count": going}
            )


def _minute(value: datetime | None) -> datetime | None:
    """Forms send times to the minute, so a saved value with seconds is not a change."""
    return value.replace(second=0, microsecond=0) if value else None


def _own(user: User, event_id: int, *, lock: bool = False) -> CommunityEvent:
    qs = CommunityEvent.objects.select_for_update() if lock else CommunityEvent.objects
    event = qs.filter(pk=event_id).first()
    if event is None:
        raise NotFound(_("Event not found."))
    if event.owner_id != user.pk and not user.is_admin:
        raise NotAllowed(_("You can only change your own events."))
    return event


@transaction.atomic
def create_event(owner: User, data: EventInput) -> CommunityEvent:
    _ensure_organiser(owner)
    _validate(data)
    event = CommunityEvent.objects.create(
        owner=owner,
        title=data.title.strip(),
        description=data.description.strip(),
        type=data.type,
        district=data.district,
        location=data.location.strip(),
        starts_at=data.starts_at,
        ends_at=data.ends_at,
        capacity=data.capacity,
        contact_phone=data.contact_phone.strip(),
        contact_email=data.contact_email.strip(),
    )
    emit("event_published", event_id=event.pk)
    return event


@transaction.atomic
def update_event(user: User, event_id: int, data: EventInput) -> CommunityEvent:
    event = _own(user, event_id, lock=True)
    if event.owner_id != user.pk:
        raise NotAllowed(_("You can only change your own events."))
    ended = event.is_over()
    new_start = _minute(data.starts_at) != _minute(event.starts_at)
    new_end = _minute(data.ends_at) != _minute(event.ends_at)
    new_place = data.location.strip() != event.location or data.district != event.district
    if ended and (new_start or new_end):
        raise DomainError(_("This event has already taken place, so its date cannot be changed."))
    _validate(data, going=event.signups.count(), start_changed=new_start)  # type: ignore[attr-defined]
    for name in ("title", "description", "location", "contact_phone", "contact_email"):
        setattr(event, name, getattr(data, name).strip())
    event.type, event.district = data.type, data.district
    event.starts_at, event.ends_at, event.capacity = data.starts_at, data.ends_at, data.capacity
    event.save()
    if new_start:  # the reminders were for the old time
        event.signups.update(reminded_hour_at=None, reminded_start_at=None)  # type: ignore[attr-defined]
    if (new_start or new_place) and not ended and event.status == CommunityEvent.Status.PUBLISHED:
        emit("event_changed", event_id=event.pk)
    return event


@transaction.atomic
def cancel_event(user: User, event_id: int) -> CommunityEvent:
    """The organiser, or the admin as moderation, cancels an event. It stays listed as cancelled."""
    event = _own(user, event_id, lock=True)
    if event.status == CommunityEvent.Status.CANCELLED:
        return event
    event.status = CommunityEvent.Status.CANCELLED
    event.save(update_fields=["status", "updated_at"])
    if user.is_admin and event.owner_id != user.pk:
        audit(user, "event.cancel", event)
    emit("event_cancelled", event_id=event.pk)
    return event


@transaction.atomic
def delete_event(user: User, event_id: int) -> None:
    event = _own(user, event_id, lock=True)
    if user.is_admin and event.owner_id != user.pk:
        audit(user, "event.delete", event)
    if event.status == CommunityEvent.Status.PUBLISHED and not event.is_over():
        going = list(event.signups.values_list("user_id", flat=True))  # type: ignore[attr-defined]
        emit("event_deleted", title=event.title, people=going)
    for image in event.images.all():  # type: ignore[attr-defined]
        image.image.delete(save=False)
    event.delete()


@transaction.atomic
def join_event(user: User, event_id: int) -> EventSignup:
    if not is_active_member(user):
        raise NotAllowed(_("Sign in to join events."))
    if user.is_admin:
        raise NotAllowed(_("The admin moderates events and does not join them."))
    event = CommunityEvent.objects.select_for_update().filter(pk=event_id).first()  # one place at a time
    if event is None:
        raise NotFound(_("Event not found."))
    if event.status == CommunityEvent.Status.CANCELLED:
        raise DomainError(_("This event was cancelled."))
    if event.owner_id == user.pk:
        raise DomainError(_("You are the organiser of this event."))
    if not is_active_member(event.owner):  # a suspended organiser cannot run it
        raise DomainError(_("This event was cancelled."))
    if event.has_ended():
        raise DomainError(_("This event has already taken place."))
    existing = EventSignup.objects.filter(event=event, user=user).first()
    if existing:
        return existing
    if event.capacity is not None and event.signups.count() >= event.capacity:  # type: ignore[attr-defined]
        raise DomainError(_("Sorry, this event is full."))
    signup = EventSignup.objects.create(event=event, user=user)
    emit("event_joined", signup_id=signup.pk)
    return signup


def leave_event(user: User, event_id: int) -> None:
    EventSignup.objects.filter(event_id=event_id, user=user).delete()


CONFIRM_SALT = "event-subscribe-confirm"  # not the unsubscribe salt: neither link can stand in for the other
CONFIRM_DAYS = 7
CONFIRM_RESEND_AFTER = timedelta(hours=1)


def subscribe(email: str, lang: str = "en") -> EventSubscriber:
    """Save the address and email it a confirmation link, at most once an hour. Nothing else is sent to it until
    the link is used."""
    email = email.strip().lower()
    invalid = DomainError(_("Enter a valid email address."))
    if len(email) > EventSubscriber._meta.get_field("email").max_length:  # type: ignore[operator]
        raise invalid  # the validator allows longer addresses than the column holds
    try:
        validate_email(email)
    except ValidationError:
        raise invalid from None
    subscriber, _created = EventSubscriber.objects.get_or_create(email=email)
    now = timezone.now()
    due = EventSubscriber.objects.filter(
        Q(requested_at__isnull=True) | Q(requested_at__lt=now - CONFIRM_RESEND_AFTER),
        pk=subscriber.pk,
        confirmed_at__isnull=True,
    ).update(requested_at=now)  # one statement, so two clicks at once send one email
    if due:
        emit("event_email_requested", email=email, lang=lang)
    return subscriber


def confirm_token(email: str) -> str:
    return signing.dumps(email, salt=CONFIRM_SALT)


def pending_confirmation(token: str) -> EventSubscriber | None:
    """The subscriber a confirmation link belongs to; None if it is forged, too old or the address is gone."""
    try:
        email = signing.loads(token, salt=CONFIRM_SALT, max_age=timedelta(days=CONFIRM_DAYS))
    except signing.BadSignature:
        return None
    return EventSubscriber.objects.filter(email=email).first()


def confirm(subscriber: EventSubscriber) -> None:
    EventSubscriber.objects.filter(pk=subscriber.pk, confirmed_at__isnull=True).update(confirmed_at=timezone.now())


def unsubscribe(email: str) -> None:
    EventSubscriber.objects.filter(email=email.strip().lower()).delete()


@transaction.atomic
def add_images(user: User, event_id: int, uploads: list) -> int:
    """Up to three photos per event, re-encoded to WebP without location data."""
    event = _own(user, event_id, lock=True)
    if event.owner_id != user.pk:
        raise NotAllowed(_("You can only change your own events."))
    taken = list(event.images.values_list("position", flat=True))  # type: ignore[attr-defined]
    if len(taken) + len(uploads) > MAX_EVENT_IMAGES:
        raise DomainError(_("An event can have up to %(count)s photos.") % {"count": MAX_EVENT_IMAGES})
    free = sorted(set(range(1, MAX_EVENT_IMAGES + 1)) - set(taken))
    photos = [to_webp(upload, 1600) for upload in uploads]  # read them all before any file is stored
    for position, photo in zip(free, photos, strict=False):
        EventImage.objects.create(event=event, image=photo, position=position)
    return len(uploads)


@transaction.atomic
def remove_image(user: User, image_id: int) -> None:
    image = EventImage.objects.select_related("event").filter(pk=image_id).first()
    if image is None or image.event.owner_id != user.pk:
        raise NotFound(_("Photo not found."))
    image.image.delete(save=False)
    image.delete()
