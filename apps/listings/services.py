"""Posting and editing food, and the stock facade.

Closing a listing and expiring listings also end their open requests, so those two live in
`apps.requests.services` (requests depend on listings, never the other way round).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from django.contrib.gis.geos import Point
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.accounts.selectors import is_active_member
from apps.core.errors import DomainError, NotAllowed, NotFound
from apps.core.events import emit
from apps.core.images import to_webp
from apps.core.services import audit
from apps.geo.models import District
from apps.listings.models import (
    MAX_DAYS_AHEAD,
    MAX_IMAGES,
    MAX_QUANTITY,
    Category,
    Fulfilment,
    Listing,
    ListingImage,
    Unit,
    unit_label,
)

GRID_DEGREES = 0.01  # about 1.1 km in Sri Lanka


def snap_to_grid(point: Point) -> Point:
    """The public position of a pickup point: the centre of its ~1 km grid cell, never the exact spot."""
    x = (int(point.x // GRID_DEGREES) + 0.5) * GRID_DEGREES
    y = (int(point.y // GRID_DEGREES) + 0.5) * GRID_DEGREES
    return Point(round(x, 5), round(y, 5), srid=4326)


class StockService:
    """Facade over the stock rules: lock the listing row, check, change the numbers, recompute the status.

    Callers lock the listing first and then any request (always that order, so two transactions cannot deadlock).
    A request holds its quantity from the moment it is made; declining, cancelling, a no-show or expiry give it
    back. Accepted, collected and completed requests keep holding it (that food has gone to someone).
    """

    @staticmethod
    def lock(listing_id: int) -> Listing:
        listing = Listing.objects.select_for_update().filter(pk=listing_id).first()
        if listing is None:
            raise NotFound(_("This food listing no longer exists."))
        return listing

    @staticmethod
    def refresh_status(listing: Listing, now: datetime | None = None) -> None:
        """Available and all-requested follow the stock; expired follows the clock; closed is a person's choice."""
        if listing.status == Listing.Status.CLOSED:
            return
        if listing.expires_at <= (now or timezone.now()):
            listing.status = Listing.Status.EXPIRED
        elif listing.quantity_available <= 0:
            listing.status = Listing.Status.SOLD_OUT
        else:
            listing.status = Listing.Status.ACTIVE

    @classmethod
    def hold(cls, listing: Listing, quantity: Decimal) -> None:
        if quantity <= 0:
            raise DomainError(_("Ask for more than 0."))
        cls.refresh_status(listing)
        if listing.status != Listing.Status.ACTIVE:
            raise DomainError(_("This food is no longer available."))
        if quantity > listing.quantity_available:
            raise DomainError(
                _("Only %(quantity)s %(unit)s left.")
                % {"quantity": format_quantity(listing.quantity_available), "unit": listing.unit_left}
            )
        listing.quantity_available -= quantity
        cls.refresh_status(listing)
        listing.save(update_fields=["quantity_available", "status", "updated_at"])
        emit("stock_changed", listing_id=listing.pk)

    @classmethod
    def release(cls, listing: Listing, quantity: Decimal) -> None:
        listing.quantity_available = min(listing.quantity_total, listing.quantity_available + quantity)
        cls.refresh_status(listing)
        listing.save(update_fields=["quantity_available", "status", "updated_at"])
        emit("stock_changed", listing_id=listing.pk)


def format_quantity(value: Decimal) -> str:
    return f"{value.normalize():f}"


@dataclass
class ListingInput:
    title: str
    category: str
    unit: str
    quantity: Any
    district: District
    area: str
    expires_at: datetime
    fulfilment: str
    safety_confirmed: bool
    description: str = ""
    prepared_at: datetime | None = None
    pickup_point: Point | None = None
    pickup_address: str = ""
    contact_phone: str = ""


def _quantity(value: Any) -> Decimal:
    try:
        qty = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise DomainError(_("Quantity must be a number.")) from None
    if not Decimal(0) < qty <= MAX_QUANTITY:
        raise DomainError(_("Quantity must be more than 0."))
    return qty


def _check_expiry(expires_at: datetime) -> None:
    now = timezone.now()
    if expires_at <= now:
        raise DomainError(_("The expiry time must be in the future."))
    if expires_at > now + timedelta(days=MAX_DAYS_AHEAD):
        raise DomainError(_("Share it within %(days)s days.") % {"days": MAX_DAYS_AHEAD})


def _ensure_donor(user: User) -> None:
    if not is_active_member(user) or user.role != User.Role.DONOR:
        raise NotAllowed(_("Only donors can post food."))


@transaction.atomic
def create_listing(donor: User, data: ListingInput, images: list[UploadedFile]) -> Listing:
    _ensure_donor(donor)
    if not data.safety_confirmed:
        raise DomainError(_("Please confirm that this food is safe to eat and not expired."))
    title = data.title.strip()
    if not title:
        raise DomainError(_("Say what the food is."))
    if data.category not in Category.values:
        raise DomainError(_("Choose a food category."))
    if data.unit not in Unit.values:
        raise DomainError(_("Choose a unit."))
    if data.fulfilment not in Fulfilment.values:
        raise DomainError(_("Choose pickup, delivery or both."))
    qty = _quantity(data.quantity)
    _check_expiry(data.expires_at)
    if data.prepared_at and data.prepared_at > timezone.now():
        raise DomainError(_("The preparation time cannot be in the future."))
    if not images:
        raise DomainError(_("Add at least one photo of the food."))
    if len(images) > MAX_IMAGES:
        raise DomainError(_("You can add up to %(count)s photos.") % {"count": MAX_IMAGES})
    photos = [_encode_image(upload) for upload in images]  # read them all first: a bad second photo stores nothing
    listing = Listing.objects.create(
        donor=donor,
        title=title,
        description=data.description.strip(),
        category=data.category,
        unit=data.unit,
        quantity_total=qty,
        quantity_available=qty,
        district=data.district,
        area=data.area.strip(),
        pickup_point=data.pickup_point,
        public_point=snap_to_grid(data.pickup_point) if data.pickup_point else data.district.centroid,
        pickup_address=data.pickup_address.strip(),
        contact_phone=data.contact_phone.strip(),
        prepared_at=data.prepared_at,
        expires_at=data.expires_at,
        fulfilment=data.fulfilment,
        safety_confirmed=True,
    )
    for position, photo in enumerate(photos, start=1):
        _save_image(listing, photo, position)
    emit("listing_created", listing_id=listing.pk)
    return listing


EDITABLE = {"title", "description", "category", "area", "pickup_address", "contact_phone", "fulfilment", "expires_at"}


def _change_total(listing: Listing, new_total: Any) -> None:
    """A new total keeps what is held: the rest is what stays on offer."""
    new_total = _quantity(new_total)
    held = listing.quantity_held
    if new_total < held:
        raise DomainError(
            _("%(quantity)s %(unit)s is already requested or handed over, so the total cannot be lower.")
            % {"quantity": format_quantity(held), "unit": unit_label(listing.unit, held)}
        )
    listing.quantity_available = new_total - held
    listing.quantity_total = new_total


def _check_changes(changes: dict[str, Any]) -> None:
    unknown = set(changes) - EDITABLE
    if unknown:
        raise ValueError(f"not editable: {sorted(unknown)}")
    if "expires_at" in changes:
        _check_expiry(changes["expires_at"])
    if "title" in changes and not str(changes["title"]).strip():
        raise DomainError(_("Say what the food is."))
    if "category" in changes and changes["category"] not in Category.values:
        raise DomainError(_("Choose a food category."))
    if "fulfilment" in changes and changes["fulfilment"] not in Fulfilment.values:
        raise DomainError(_("Choose pickup, delivery or both."))


def _minute(value: datetime) -> datetime:
    """Forms send times to the minute, so a saved value with seconds is not a change."""
    return value.replace(second=0, microsecond=0)


@transaction.atomic
def update_listing(donor: User, listing_id: int, **changes: Any) -> Listing:
    listing = StockService.lock(listing_id)
    if listing.donor_id != donor.pk:
        raise NotAllowed(_("You can only change your own listings."))
    if listing.status == Listing.Status.CLOSED:
        raise DomainError(_("This listing is closed."))
    address, expiry = listing.pickup_address, _minute(listing.expires_at)
    if "quantity_total" in changes:
        _change_total(listing, changes.pop("quantity_total"))
    _check_changes(changes)
    for field, value in changes.items():
        setattr(listing, field, value.strip() if isinstance(value, str) else value)
    StockService.refresh_status(listing)
    listing.save()
    emit("stock_changed", listing_id=listing.pk)
    new_expiry = _minute(listing.expires_at)
    if new_expiry > expiry:  # a later time deserves its own reminder
        listing.requests.filter(status="accepted").update(pickup_reminded_at=None)  # type: ignore[attr-defined]
    if listing.pickup_address != address or new_expiry != expiry:
        emit("pickup_changed", listing_id=listing.pk)
    return listing


@transaction.atomic
def delete_listing(actor: User, listing_id: int) -> None:
    """A donor can delete food nobody has asked for; anything with requests is closed instead.
    The admin can delete any listing (spam or abuse); its requests and ratings go with it."""
    listing = StockService.lock(listing_id)
    if actor.is_admin:
        audit(actor, "listing.delete", listing)
        asked = listing.requests.filter(status__in=["pending", "accepted"])  # type: ignore[attr-defined]
        emit("listing_deleted", food=listing.title, people=list(asked.values_list("recipient_id", flat=True)))
    elif listing.donor_id != actor.pk:
        raise NotAllowed(_("You can only change your own listings."))
    elif listing.requests.exists():  # type: ignore[attr-defined]
        raise DomainError(_("Someone has already requested this food. Close the listing instead."))
    for image in listing.images.all():  # type: ignore[attr-defined]
        image.image.delete(save=False)
        image.thumbnail.delete(save=False)
    listing.delete()


def _encode_image(upload: UploadedFile) -> tuple[ContentFile, ContentFile]:
    """Re-encode to WebP without location data: a full-size photo and a card-size thumbnail (nothing is stored yet)."""
    return to_webp(upload, 1600), to_webp(upload, 640, quality=75)


def _save_image(listing: Listing, photo: tuple[ContentFile, ContentFile], position: int) -> ListingImage:
    full, thumb = photo
    return ListingImage.objects.create(listing=listing, image=full, thumbnail=thumb, position=position)


@transaction.atomic
def add_image(donor: User, listing_id: int, upload: UploadedFile) -> ListingImage:
    listing = StockService.lock(listing_id)
    if listing.donor_id != donor.pk:
        raise NotAllowed(_("You can only change your own listings."))
    positions = list(listing.images.values_list("position", flat=True))  # type: ignore[attr-defined]
    if len(positions) >= MAX_IMAGES:
        raise DomainError(_("You can add up to %(count)s photos.") % {"count": MAX_IMAGES})
    free = min(set(range(1, MAX_IMAGES + 1)) - set(positions))
    image = _save_image(listing, _encode_image(upload), free)
    emit("listing_changed", listing_id=listing.pk)
    return image


@transaction.atomic
def remove_image(donor: User, image_id: int) -> None:
    image = ListingImage.objects.select_related("listing").filter(pk=image_id).first()
    if image is None:
        raise NotFound(_("Photo not found."))
    listing = StockService.lock(image.listing_id)
    if listing.donor_id != donor.pk:
        raise NotAllowed(_("You can only change your own listings."))
    if listing.images.count() <= 1:  # type: ignore[attr-defined]
        raise DomainError(_("A listing needs at least one photo."))
    image.image.delete(save=False)
    image.thumbnail.delete(save=False)
    emit("listing_changed", listing_id=listing.pk)
    image.delete()
