"""Phase 7a: suspension takes content off the site (A2-H1) and a stranger cannot lock you out of sign-in (A2-H2)."""

import pytest
from django.core import mail
from django.core.cache import cache

from apps.accounts.moderation import suspend
from apps.core.errors import DomainError
from apps.events.models import CommunityEvent
from apps.events.selectors import upcoming
from apps.events.services import create_event, join_event
from apps.listings.models import Listing
from apps.listings.selectors import available
from apps.notifications.models import Notification
from apps.requests.models import FoodRequest
from apps.requests.services import change_status, create_request, respond
from tests.unit.test_community import event_input

pytestmark = pytest.mark.django_db
S = FoodRequest.Status


# ---------- A2-H1: suspension ----------


def test_suspending_a_donor_closes_their_food_and_declines_waiting_requests(make_listing, make_user, donor, admin_user):
    listing = make_listing()
    waiting = create_request(make_user(email="a@e2e.example.test"), listing.pk, 2)
    accepted = create_request(make_user(email="b@e2e.example.test"), listing.pk, 3)
    respond(donor, accepted.pk, accept=True)

    suspend(admin_user, donor.pk, True)

    listing.refresh_from_db()
    waiting.refresh_from_db()
    accepted.refresh_from_db()
    assert listing.status == Listing.Status.CLOSED and listing not in available()
    assert waiting.status == S.DECLINED and "suspended" in waiting.decline_reason
    assert accepted.status == S.ACCEPTED  # an agreed handover carries on
    assert Listing.objects.get(pk=listing.pk).quantity_available == 7  # the declined 2 went back to the listing


def test_suspending_an_organiser_cancels_their_events_and_tells_attendees(
    make_ngo, make_user, kandy, admin_user, django_capture_on_commit_callbacks
):
    ngo = make_ngo()
    event = create_event(ngo, event_input(kandy))
    attendee = make_user(email="going@e2e.example.test")
    join_event(attendee, event.pk)

    with django_capture_on_commit_callbacks(execute=True):
        suspend(admin_user, ngo.pk, True)

    event.refresh_from_db()
    assert event.status == CommunityEvent.Status.CANCELLED and event not in upcoming()
    assert Notification.objects.filter(user=attendee, kind="event_cancelled").exists()


def test_restoring_the_account_does_not_reopen_anything(make_listing, donor, admin_user):
    listing = make_listing()
    suspend(admin_user, donor.pk, True)
    suspend(admin_user, donor.pk, False)
    listing.refresh_from_db()
    assert listing.status == Listing.Status.CLOSED


def test_a_request_to_a_suspended_donor_is_refused_even_if_the_listing_is_still_open(make_listing, make_user, donor):
    """The second line of defence: a listing that somehow stayed open (a race, a restore from backup)."""
    listing = make_listing()
    donor.is_suspended, donor.is_active = True, False
    donor.save(update_fields=["is_suspended", "is_active"])
    with pytest.raises(DomainError, match="no longer available"):
        create_request(make_user(email="c@e2e.example.test"), listing.pk, 1)
    assert not FoodRequest.objects.exists()


def test_joining_an_event_of_a_suspended_organiser_is_refused(make_ngo, make_user, kandy):
    ngo = make_ngo()
    event = create_event(ngo, event_input(kandy))
    ngo.is_suspended, ngo.is_active = True, False
    ngo.save(update_fields=["is_suspended", "is_active"])
    with pytest.raises(DomainError, match="cancelled"):
        join_event(make_user(email="d@e2e.example.test"), event.pk)


def test_other_donors_keep_their_food_when_one_is_suspended(make_listing, make_user, donor, admin_user):
    other = make_user(email="other-donor@e2e.example.test", role="donor")
    mine, theirs = make_listing(), make_listing(owner=other)
    suspend(admin_user, donor.pk, True)
    mine.refresh_from_db()
    theirs.refresh_from_db()
    assert mine.status == Listing.Status.CLOSED and theirs.status == Listing.Status.ACTIVE


def test_a_declined_handover_cannot_be_moved_by_the_suspended_donor_flow(make_listing, make_user, donor, admin_user):
    """Sanity: nothing in the takedown touches requests that were already finished."""
    listing = make_listing()
    request = create_request(make_user(email="e@e2e.example.test"), listing.pk, 1)
    respond(donor, request.pk, accept=True)
    change_status(request.recipient, request.pk, S.CANCELLED)
    suspend(admin_user, donor.pk, True)
    request.refresh_from_db()
    assert request.status == S.CANCELLED


# ---------- A2-H2: sign-in lockout ----------

GOOD = "throwaway-pass-123"
LOGIN = "/en/accounts/login/"


@pytest.fixture
def limits_on(settings):
    settings.ACCOUNT_RATE_LIMITS = {"login": "30/m/ip", "login_failed": "10/m/ip,5/5m/key"}
    cache.clear()
    return settings


def _try(client, email, password, address):
    return client.post(LOGIN, {"login": email, "password": password}, REMOTE_ADDR=address)


def _signed_in(response) -> bool:
    return response.status_code == 302


def test_a_stranger_cannot_lock_the_owner_out(client, make_user, limits_on):
    from django.test import Client

    make_user(email="owner@e2e.example.test")
    for _ in range(6):
        assert not _signed_in(_try(client, "owner@e2e.example.test", "wrong-guess", "203.0.113.9"))
    # the stranger is now blocked, even with the right password
    assert not _signed_in(_try(client, "owner@e2e.example.test", GOOD, "203.0.113.9"))
    # the owner, from their own address, signs in at once
    assert _signed_in(_try(Client(), "owner@e2e.example.test", GOOD, "198.51.100.7"))


def test_the_stranger_check_can_fail(client, make_user, limits_on):
    """Same address, same email: the limit still bites (so the test above would fail if the limit were off)."""
    make_user(email="owner@e2e.example.test")
    for _ in range(5):
        _try(client, "owner@e2e.example.test", "wrong-guess", "203.0.113.9")
    assert not _signed_in(_try(client, "owner@e2e.example.test", GOOD, "203.0.113.9"))


def test_guessing_one_email_from_many_addresses_hits_the_ceiling(client, make_user, limits_on, monkeypatch):
    from apps.accounts import adapters

    monkeypatch.setattr(adapters, "EMAIL_CEILING", {"login_failed_email": "6/h/key"})
    make_user(email="owner@e2e.example.test")
    for n in range(6):
        _try(client, "owner@e2e.example.test", "wrong-guess", f"203.0.113.{n + 10}")
    from django.test import Client

    assert not _signed_in(_try(Client(), "owner@e2e.example.test", GOOD, "198.51.100.7"))


def test_a_good_sign_in_does_not_use_up_the_ceiling(client, make_user, limits_on, monkeypatch):
    from django.test import Client

    from apps.accounts import adapters

    monkeypatch.setattr(adapters, "EMAIL_CEILING", {"login_failed_email": "2/h/key"})
    make_user(email="owner@e2e.example.test")
    for _ in range(5):
        assert _signed_in(_try(Client(), "owner@e2e.example.test", GOOD, "198.51.100.7"))


def test_the_owner_is_told_once_an_hour(client, make_user, limits_on, django_capture_on_commit_callbacks):
    owner = make_user(email="owner@e2e.example.test")
    with django_capture_on_commit_callbacks(execute=True):
        for _ in range(9):
            _try(client, "owner@e2e.example.test", "wrong-guess", "203.0.113.9")
    notes = Notification.objects.filter(user=owner, kind="signin_blocked")
    assert notes.count() == 1
    assert any("wrong passwords" in m.subject for m in mail.outbox)


def test_no_notice_for_an_unknown_address(client, limits_on):
    for _ in range(9):
        _try(client, "nobody@e2e.example.test", "wrong-guess", "203.0.113.9")
    assert not Notification.objects.filter(kind="signin_blocked").exists()


def test_the_admin_form_cannot_flip_the_suspended_flag_around_the_takedown(admin_user, donor, rf):
    from django.contrib.admin.sites import site

    from apps.accounts.models import User

    request = rf.get("/")
    request.user = admin_user
    readonly = site._registry[User].get_readonly_fields(request, donor)
    assert {"is_suspended", "is_active"} <= set(readonly)
