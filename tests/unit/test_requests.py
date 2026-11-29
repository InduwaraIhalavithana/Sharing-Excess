"""Requesting food and the handover lifecycle (v2 rules R1-R16 in docs/rules.md)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.core.errors import Conflict, DomainError, NotAllowed, NotFound
from apps.listings.models import Listing
from apps.organisations.models import NgoProfile
from apps.requests.machine import IllegalTransition
from apps.requests.models import FoodRequest
from apps.requests.selectors import actions_for, contact_for, held_quantity, requests_for
from apps.requests.services import (
    change_status,
    close_listing,
    create_request,
    expire_due_listings,
    respond,
)
from tests.unit.conftest import dec

pytestmark = pytest.mark.django_db
S = FoodRequest.Status


def fresh(listing: Listing) -> Listing:
    return Listing.objects.get(pk=listing.pk)


# ---------- making a request ----------


def test_a_request_holds_its_quantity_at_once(make_listing, recipient):
    listing = make_listing(quantity="10")
    request = create_request(recipient, listing.pk, "4", message="  For my family ")
    assert request.status == S.PENDING and request.message == "For my family"
    assert fresh(listing).quantity_available == dec(6)


def test_asking_for_everything_marks_the_listing_all_requested(make_listing, recipient):
    listing = make_listing(quantity="2")
    create_request(recipient, listing.pk, 2)
    assert fresh(listing).status == Listing.Status.SOLD_OUT


def test_approved_ngos_can_request(make_listing, make_ngo):
    assert create_request(make_ngo(), make_listing().pk, 1).status == S.PENDING


def test_pending_ngos_wait_for_approval(make_listing, make_ngo):
    with pytest.raises(NotAllowed, match="waiting for admin approval"):
        create_request(make_ngo(status=NgoProfile.Status.PENDING), make_listing().pk, 1)


@pytest.mark.parametrize("who", ["donor", "admin_user"])
def test_donors_and_the_admin_cannot_request(request, make_listing, who):
    with pytest.raises(NotAllowed, match="Only recipients and approved NGOs"):
        create_request(request.getfixturevalue(who), make_listing().pk, 1)


def test_suspended_recipients_cannot_request(make_listing, recipient):
    recipient.is_suspended = True
    recipient.save()
    with pytest.raises(NotAllowed):
        create_request(recipient, make_listing().pk, 1)


def test_nobody_requests_their_own_food(make_listing, make_user):
    # A recipient account cannot own listings, so make the listing's donor field point at the recipient directly.
    recipient = make_user(email="both@e2e.example.test")
    listing = make_listing()
    Listing.objects.filter(pk=listing.pk).update(donor=recipient)
    with pytest.raises(DomainError, match="your own food"):
        create_request(recipient, listing.pk, 1)


@pytest.mark.parametrize("qty", ["0", "-1", "abc"])
def test_quantity_must_be_positive(make_listing, recipient, qty):
    with pytest.raises(DomainError):
        create_request(recipient, make_listing().pk, qty)


def test_cannot_ask_for_more_than_is_left(make_listing, recipient):
    with pytest.raises(DomainError, match="Only 3 portions left"):
        create_request(recipient, make_listing(quantity="3").pk, 4)


def test_expired_and_closed_food_cannot_be_requested(make_listing, recipient):
    expired = make_listing()
    Listing.objects.filter(pk=expired.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
    closed = make_listing()
    Listing.objects.filter(pk=closed.pk).update(status=Listing.Status.CLOSED)
    for listing in (expired, closed):
        with pytest.raises(DomainError, match="no longer available"):
            create_request(recipient, listing.pk, 1)


def test_missing_listing(recipient):
    with pytest.raises(NotFound):
        create_request(recipient, 999_999, 1)


def test_one_open_request_per_person_per_listing(make_listing, recipient):
    listing = make_listing()
    first = create_request(recipient, listing.pk, 1)
    with pytest.raises(Conflict, match="already have an open request"):
        create_request(recipient, listing.pk, 1)
    respond(listing.donor, first.pk, accept=False, reason="Gone")
    assert create_request(recipient, listing.pk, 1).status == S.PENDING  # a new request after a decline is fine


def test_a_double_click_or_retry_never_creates_two_requests(make_listing, recipient):
    listing = make_listing(quantity="10")
    first = create_request(recipient, listing.pk, 2, idempotency_key="form-123")
    again = create_request(recipient, listing.pk, 2, idempotency_key="form-123")
    assert first.pk == again.pk
    assert FoodRequest.objects.count() == 1 and fresh(listing).quantity_available == dec(8)


def test_a_failed_attempt_does_not_use_up_the_key(make_listing, recipient):
    listing = make_listing(quantity="1")
    with pytest.raises(DomainError):
        create_request(recipient, listing.pk, 5, idempotency_key="k1")
    assert create_request(recipient, listing.pk, 1, idempotency_key="k1").status == S.PENDING


# ---------- answering ----------


def test_accepting_keeps_the_hold_and_shares_contact_details(make_listing, recipient):
    listing = make_listing(quantity="5")
    request = create_request(recipient, listing.pk, 2)
    assert contact_for(request, recipient) is None and contact_for(request, listing.donor) is None
    respond(listing.donor, request.pk, accept=True)
    request.refresh_from_db()
    assert request.status == S.ACCEPTED and request.responded_at
    assert fresh(listing).quantity_available == dec(3)
    to_recipient = contact_for(request, recipient)
    assert to_recipient and to_recipient.phone == "0771234567" and to_recipient.address == "12 Temple Road"
    to_donor = contact_for(request, listing.donor)
    assert to_donor and to_donor.email == recipient.email


def test_nobody_else_sees_contact_details(make_listing, recipient, make_user):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    respond(listing.donor, request.pk, accept=True)
    assert contact_for(request, make_user(email="stranger@e2e.example.test")) is None


def test_contact_details_are_hidden_30_days_after_completion(make_listing, recipient):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    respond(listing.donor, request.pk, accept=True)
    change_status(listing.donor, request.pk, S.COMPLETED)
    request.refresh_from_db()
    assert contact_for(request, recipient) is not None
    request.completed_at = timezone.now() - timedelta(days=31)
    assert contact_for(request, recipient) is None


def test_declining_needs_a_reason_and_returns_the_stock(make_listing, recipient):
    listing = make_listing(quantity="5")
    request = create_request(recipient, listing.pk, 5)
    with pytest.raises(DomainError, match="reason"):
        respond(listing.donor, request.pk, accept=False, reason="  ")
    respond(listing.donor, request.pk, accept=False, reason="Already given away")
    request.refresh_from_db()
    assert request.status == S.DECLINED and request.decline_reason == "Already given away"
    listing = fresh(listing)
    assert listing.quantity_available == dec(5) and listing.status == Listing.Status.ACTIVE


def test_only_the_donor_answers(make_listing, recipient, admin_user, make_user):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    for who in (recipient, admin_user):
        with pytest.raises(NotAllowed, match="Only the donor"):
            respond(who, request.pk, accept=True)
    with pytest.raises(NotFound):  # a stranger is not told that the request exists
        respond(make_user(email="x@e2e.example.test"), request.pk, accept=True)


def test_a_request_is_answered_once(make_listing, recipient):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    respond(listing.donor, request.pk, accept=True)
    with pytest.raises(IllegalTransition):
        respond(listing.donor, request.pk, accept=False, reason="Changed my mind")


# ---------- the handover ----------


def accepted(make_listing, recipient, qty="2", total="5"):
    listing = make_listing(quantity=total)
    request = create_request(recipient, listing.pk, qty)
    respond(listing.donor, request.pk, accept=True)
    return listing, request


def test_full_handover_collect_then_complete(make_listing, recipient):
    listing, request = accepted(make_listing, recipient)
    change_status(recipient, request.pk, S.COLLECTED)
    change_status(recipient, request.pk, S.COMPLETED)
    request.refresh_from_db()
    assert request.status == S.COMPLETED and request.collected_at and request.completed_at
    assert fresh(listing).quantity_available == dec(3)  # handed over food stays taken


def test_the_donor_can_complete_straight_from_accepted(make_listing, recipient):
    listing, request = accepted(make_listing, recipient)
    change_status(listing.donor, request.pk, S.COMPLETED)
    request.refresh_from_db()
    assert request.collected_at == request.completed_at


def test_the_recipient_completes_only_after_collecting(make_listing, recipient):
    _listing, request = accepted(make_listing, recipient)
    with pytest.raises(IllegalTransition, match="cannot be marked completed"):
        change_status(recipient, request.pk, S.COMPLETED)


@pytest.mark.parametrize("who", ["recipient", "donor"])
def test_cancelling_an_accepted_request_returns_the_stock(make_listing, recipient, who):
    listing, request = accepted(make_listing, recipient)
    actor = recipient if who == "recipient" else listing.donor
    change_status(actor, request.pk, S.CANCELLED, reason="Plans changed")
    request.refresh_from_db()
    assert request.status == S.CANCELLED and request.decline_reason == "Plans changed"
    assert fresh(listing).quantity_available == dec(5)


def test_the_recipient_can_cancel_while_pending_but_the_donor_declines_instead(make_listing, recipient):
    listing = make_listing(quantity="5")
    request = create_request(recipient, listing.pk, 2)
    with pytest.raises(IllegalTransition):
        change_status(listing.donor, request.pk, S.CANCELLED)
    change_status(recipient, request.pk, S.CANCELLED)
    assert fresh(listing).quantity_available == dec(5)


def test_no_show_is_the_donors_call_and_returns_the_stock(make_listing, recipient):
    listing, request = accepted(make_listing, recipient)
    with pytest.raises(IllegalTransition, match="recipient cannot mark"):
        change_status(recipient, request.pk, S.NO_SHOW)
    change_status(listing.donor, request.pk, S.NO_SHOW)
    assert fresh(listing).quantity_available == dec(5)


def test_final_statuses_do_not_move(make_listing, recipient):
    listing, request = accepted(make_listing, recipient)
    change_status(listing.donor, request.pk, S.NO_SHOW)
    for target in (S.CANCELLED, S.COLLECTED, S.COMPLETED):
        with pytest.raises(IllegalTransition):
            change_status(listing.donor, request.pk, target)
    assert fresh(listing).quantity_available == dec(5)  # released exactly once


def test_strangers_cannot_touch_a_request(make_listing, recipient, make_user):
    _listing, request = accepted(make_listing, recipient)
    with pytest.raises(NotFound):
        change_status(make_user(email="s@e2e.example.test"), request.pk, S.CANCELLED)
    with pytest.raises(DomainError, match="not a valid status"):
        change_status(recipient, request.pk, S.ACCEPTED)
    with pytest.raises(NotFound):
        change_status(recipient, 999_999, S.CANCELLED)


def test_buttons_follow_the_state_machine(make_listing, recipient):
    listing, request = accepted(make_listing, recipient)
    request.refresh_from_db()
    assert set(actions_for(request, listing.donor)) == {S.CANCELLED, S.COLLECTED, S.COMPLETED, S.NO_SHOW}
    assert set(actions_for(request, recipient)) == {S.CANCELLED, S.COLLECTED}


def test_who_sees_which_requests(make_listing, recipient, admin_user, make_ngo):
    listing = make_listing()
    mine = create_request(recipient, listing.pk, 1)
    other = create_request(make_ngo(), listing.pk, 1)
    assert list(requests_for(recipient)) == [mine]
    assert set(requests_for(listing.donor)) == {mine, other}
    assert set(requests_for(admin_user)) == {mine, other}


# ---------- closing and expiry ----------


def test_closing_declines_unanswered_requests_but_keeps_accepted_ones(make_listing, recipient, make_ngo):
    listing = make_listing(quantity="10")
    waiting = create_request(make_ngo(), listing.pk, 3)
    agreed = create_request(recipient, listing.pk, 2)
    respond(listing.donor, agreed.pk, accept=True)
    close_listing(listing.donor, listing.pk)
    waiting.refresh_from_db()
    agreed.refresh_from_db()
    assert waiting.status == S.DECLINED and "closed" in waiting.decline_reason
    assert agreed.status == S.ACCEPTED
    listing = fresh(listing)
    assert listing.status == Listing.Status.CLOSED and listing.quantity_available == dec(8)


def test_closing_rules(make_listing, recipient, admin_user):
    from apps.core.models import AuditLog

    listing = make_listing()
    with pytest.raises(NotAllowed):
        close_listing(recipient, listing.pk)
    close_listing(admin_user, listing.pk, reason="Spam")
    assert AuditLog.objects.filter(action="listing.close").exists()
    assert close_listing(admin_user, listing.pk).status == Listing.Status.CLOSED  # closing twice is harmless


def test_expiry_ends_unanswered_requests_and_returns_their_stock(make_listing, recipient, make_ngo):
    listing = make_listing(quantity="10")
    waiting = create_request(make_ngo(), listing.pk, 3)
    agreed = create_request(recipient, listing.pk, 2)
    respond(listing.donor, agreed.pk, accept=True)
    keep = make_listing()
    Listing.objects.filter(pk=listing.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
    assert expire_due_listings() == 1
    waiting.refresh_from_db()
    agreed.refresh_from_db()
    assert waiting.status == S.EXPIRED and agreed.status == S.ACCEPTED
    listing = fresh(listing)
    assert listing.status == Listing.Status.EXPIRED and listing.quantity_available == dec(8)
    assert fresh(keep).status == Listing.Status.ACTIVE
    assert expire_due_listings() == 0  # nothing left to do


def test_available_plus_held_equals_total(make_listing, recipient, make_ngo):
    listing = make_listing(quantity="10")
    create_request(recipient, listing.pk, 3)
    declined = create_request(make_ngo(), listing.pk, 4)
    respond(listing.donor, declined.pk, accept=False, reason="No")
    listing = fresh(listing)
    assert listing.quantity_available + held_quantity(listing) == listing.quantity_total
