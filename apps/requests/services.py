"""Requesting food and moving a request through its lifecycle. Every change locks the listing first, then the
request, and changes stock only through StockService. Listing steps that end requests (closing, expiry) live here
too, because they change requests."""

from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.accounts.selectors import is_active_member
from apps.core.errors import Conflict, DomainError, NotAllowed, NotFound
from apps.core.events import emit
from apps.core.services import audit, run_once
from apps.listings.models import Listing
from apps.listings.services import StockService
from apps.organisations.selectors import can_request_food
from apps.requests import machine
from apps.requests.machine import Actor
from apps.requests.models import FoodRequest

S = FoodRequest.Status


def _quantity(value: Any) -> Decimal:
    try:
        qty = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise DomainError(_("Quantity must be a number.")) from None
    if not qty.is_finite():  # "NaN" parses, but cannot be compared
        raise DomainError(_("Quantity must be a number."))
    if qty <= 0:
        raise DomainError(_("Ask for more than 0."))
    return qty


def create_request(
    recipient: User, listing_id: int, quantity: Any, message: str = "", idempotency_key: str | None = None
) -> FoodRequest:
    """Hold `quantity` of a listing for this recipient. Retrying with the same key returns the same request."""
    if not can_request_food(recipient):
        if recipient.role == User.Role.NGO and is_active_member(recipient):
            raise NotAllowed(_("Your organisation is waiting for admin approval."))
        raise NotAllowed(_("Only recipients and approved NGOs can request food."))
    qty = _quantity(quantity)

    def create() -> FoodRequest:
        listing = StockService.lock(listing_id)
        if listing.donor_id == recipient.pk:
            raise DomainError(_("You cannot request your own food."))
        if not is_active_member(listing.donor):  # a suspended or deleted donor can no longer answer
            raise DomainError(_("This food is no longer available."))
        open_statuses = [S.PENDING, S.ACCEPTED]
        if FoodRequest.objects.filter(listing=listing, recipient=recipient, status__in=open_statuses).exists():
            raise Conflict(_("You already have an open request for this food."))
        StockService.hold(listing, qty)
        try:
            with transaction.atomic():
                request = FoodRequest.objects.create(
                    recipient=recipient, listing=listing, quantity=qty, message=message.strip()[:500]
                )
        except IntegrityError:
            raise Conflict(_("You already have an open request for this food.")) from None
        emit("request_created", request_id=request.pk)
        return request

    with transaction.atomic():
        request, _created = run_once(recipient, idempotency_key, "request_food", FoodRequest, create)
    return request


def _lock(request_id: int) -> tuple[FoodRequest, Listing]:
    """The request and its listing, both locked: listing first, then request."""
    listing_id = FoodRequest.objects.filter(pk=request_id).values_list("listing_id", flat=True).first()
    if listing_id is None:
        raise NotFound(_("Request not found."))
    listing = StockService.lock(listing_id)
    request = FoodRequest.objects.select_for_update().get(pk=request_id)
    return request, listing


def _actor(user: User, request: FoodRequest, listing: Listing) -> Actor:
    if request.recipient_id == user.pk:
        return Actor.RECIPIENT
    if listing.donor_id == user.pk:
        return Actor.DONOR
    raise NotFound(_("Request not found."))  # 404, not 403: do not confirm that it exists


def _move(request: FoodRequest, listing: Listing, target: str, actor: Actor, reason: str = "") -> None:
    machine.check(request.status, target, actor)
    now = timezone.now()
    request.status = target
    if target in (S.ACCEPTED, S.DECLINED):
        request.responded_at = now
    if target == S.COLLECTED:
        request.collected_at = now
    if target == S.COMPLETED:
        request.completed_at = now
        request.collected_at = request.collected_at or now
    if reason:
        request.decline_reason = reason[:500]
    request.save()
    if target in machine.RELEASES_STOCK:
        StockService.release(listing, request.quantity)
    # The status travels with the event: by the time handlers run, the request may have moved on again.
    emit(f"request_{target}", request_id=request.pk, actor=actor.value, status=target)


@transaction.atomic
def respond(donor: User, request_id: int, *, accept: bool, reason: str = "") -> FoodRequest:
    """The donor accepts (contact details are then shared) or declines (a reason is required; stock returns)."""
    reason = reason.strip()
    if not accept and not reason:
        raise DomainError(_("Please give a reason for declining."))
    request, listing = _lock(request_id)
    if listing.donor_id != donor.pk:
        if request.recipient_id == donor.pk or donor.is_admin:
            raise NotAllowed(_("Only the donor can answer this request."))
        raise NotFound(_("Request not found."))
    if accept and request.status == S.PENDING and not is_active_member(request.recipient):
        raise DomainError(_("This person can no longer receive food. Please decline the request."))
    _move(request, listing, S.ACCEPTED if accept else S.DECLINED, Actor.DONOR, "" if accept else reason)
    return request


@transaction.atomic
def change_status(user: User, request_id: int, target: str, reason: str = "") -> FoodRequest:
    """Handover progress: collected, completed or no-show; or cancelled (which returns the stock)."""
    if target not in (S.CANCELLED, S.COLLECTED, S.COMPLETED, S.NO_SHOW):
        raise DomainError(_("That is not a valid status."))
    request, listing = _lock(request_id)
    actor = _actor(user, request, listing)
    _move(request, listing, target, actor, reason.strip() if target == S.CANCELLED else "")
    return request


def _end_pending(listing: Listing, target: str, reason: str = "") -> int:
    """Move every unanswered request on a locked listing to `target`, returning their stock."""
    pending = list(FoodRequest.objects.select_for_update().filter(listing=listing, status=S.PENDING))
    for request in pending:
        _move(request, listing, target, Actor.SYSTEM, reason)
    return len(pending)


@transaction.atomic
def close_listing(actor: User, listing_id: int, reason: str = "") -> Listing:
    """Close a listing. Unanswered requests are declined (stock returned); accepted ones go on to the handover."""
    listing = StockService.lock(listing_id)
    by_admin = actor.is_admin and listing.donor_id != actor.pk
    if listing.donor_id != actor.pk and not actor.is_admin:
        raise NotAllowed(_("You can only change your own listings."))
    if listing.status == Listing.Status.CLOSED:
        return listing
    reason = reason.strip()
    _end_pending(listing, S.DECLINED, reason or str(_("The donor closed this listing.")))
    listing.status = Listing.Status.CLOSED
    listing.save(update_fields=["status", "updated_at"])
    if by_admin:
        audit(actor, "listing.close", listing, reason=reason)
        emit("listing_removed", listing_id=listing.pk, reason=reason)
    emit("stock_changed", listing_id=listing.pk)
    return listing


def expire_due_listings(now: datetime | None = None) -> int:
    """Mark listings past their expiry time as expired and return what their unanswered requests held.
    Accepted requests are not touched: that handover was agreed. Returns the number of listings expired."""
    now = now or timezone.now()
    count = 0
    with transaction.atomic():
        due = list(
            Listing.objects.select_for_update(skip_locked=True).filter(
                status__in=[Listing.Status.ACTIVE, Listing.Status.SOLD_OUT], expires_at__lte=now
            )
        )
        for listing in due:
            _end_pending(listing, S.EXPIRED)
            listing.status = Listing.Status.EXPIRED
            listing.save(update_fields=["status", "updated_at"])
            emit("stock_changed", listing_id=listing.pk)
            count += 1
    return count
