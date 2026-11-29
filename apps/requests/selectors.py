"""Who may see what. Contact details (pickup address, phone, email) are shared only between the donor and the one
recipient whose request was accepted, and only until 30 days after the handover was completed."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from django.db.models import Q, QuerySet, Sum
from django.utils import timezone

from apps.listings.models import Listing
from apps.requests.machine import HOLDING, SHARED, Actor, next_statuses
from apps.requests.models import FoodRequest

CONTACT_KEPT_DAYS = 30


@dataclass(frozen=True)
class Contact:
    name: str
    phone: str
    email: str
    address: str = ""


def _contact_open(request: FoodRequest) -> bool:
    if request.status not in SHARED:
        return False
    cutoff = timezone.now() - timedelta(days=CONTACT_KEPT_DAYS)
    return not (request.completed_at and request.completed_at < cutoff)


def contact_for(request: FoodRequest, viewer: Any) -> Contact | None:
    """The other side's contact details, if `viewer` may see them now; otherwise None."""
    if not _contact_open(request):
        return None
    listing = request.listing
    if viewer.pk == request.recipient_id:
        donor = listing.donor
        return Contact(
            name=donor.name,
            phone=listing.contact_phone or donor.phone,
            email=donor.email,
            address=listing.pickup_address or listing.area,
        )
    if viewer.pk == listing.donor_id:
        recipient = request.recipient
        return Contact(name=recipient.name, phone=recipient.phone, email=recipient.email)
    return None


def requests_for(user: Any) -> QuerySet[FoodRequest]:
    """Recipients see the requests they made; donors the requests on their listings; the admin sees all."""
    qs = FoodRequest.objects.select_related("listing", "listing__donor", "recipient")
    if user.is_admin:
        return qs
    return qs.filter(Q(recipient=user) | Q(listing__donor=user))


def actions_for(request: FoodRequest, user: Any) -> list[str]:
    if user.pk == request.recipient_id:
        return next_statuses(request.status, Actor.RECIPIENT)
    if user.pk == request.listing.donor_id:
        return next_statuses(request.status, Actor.DONOR)
    return []


def held_quantity(listing: Listing) -> Any:
    """What the listing's requests hold right now (for the stock self-check: available + held = total)."""
    return listing.requests.filter(status__in=HOLDING).aggregate(total=Sum("quantity"))["total"] or 0  # type: ignore[attr-defined]
