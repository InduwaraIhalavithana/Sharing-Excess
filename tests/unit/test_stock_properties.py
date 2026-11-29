"""Property-based tests (Hypothesis): whatever people do, in any order, the stock stays right.

- The state machine table: final statuses have no way out, and stock is released at most once per request.
- Random sequences of request / accept / decline / cancel / collect / complete / no-show / expire / close against
  the real database always keep 0 <= available <= total and available + held = total.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from apps.core.errors import DomainError
from apps.listings.models import Listing
from apps.requests import machine
from apps.requests.machine import FINAL, HOLDING, RELEASES_STOCK, TRANSITIONS, Actor
from apps.requests.models import FoodRequest
from apps.requests.selectors import held_quantity
from apps.requests.services import change_status, close_listing, create_request, expire_due_listings, respond

S = FoodRequest.Status
ALL = list(S.values)


# ---------- the transition table ----------


def test_final_statuses_have_no_way_out():
    for current in FINAL:
        for actor in Actor:
            assert machine.next_statuses(current, actor) == []


def test_every_release_starts_from_a_holding_status():
    for target in RELEASES_STOCK:
        for sources in TRANSITIONS[target].values():
            assert sources <= HOLDING


def test_released_statuses_never_hold_again():
    holding_targets = {t for t in TRANSITIONS if t in HOLDING}
    for target in holding_targets:
        for sources in TRANSITIONS[target].values():
            assert not sources & RELEASES_STOCK


@given(st.lists(st.tuples(st.sampled_from(ALL), st.sampled_from(list(Actor))), max_size=30))
def test_random_walks_only_take_listed_moves(steps):
    status, released = S.PENDING, 0
    for target, actor in steps:
        if machine.allowed(status, target, actor):
            status = target
            released += target in RELEASES_STOCK
        else:
            with pytest.raises(machine.IllegalTransition):
                machine.check(status, target, actor)
    assert released <= 1


# ---------- the real thing, against the database ----------

Step = st.one_of(
    st.tuples(st.just("request"), st.integers(0, 2), st.integers(1, 6)),
    st.tuples(
        st.sampled_from(
            ["accept", "decline", "cancel", "donor_cancel", "collect", "complete", "donor_complete", "no_show"]
        ),
        st.integers(0, 2),
        st.just(0),
    ),
    st.tuples(st.sampled_from(["expire", "close"]), st.just(0), st.just(0)),
)


def check_invariants(listing: Listing) -> None:
    listing.refresh_from_db()
    held = held_quantity(listing)
    assert Decimal(0) <= listing.quantity_available <= listing.quantity_total
    assert listing.quantity_available + held == listing.quantity_total


@pytest.mark.django_db
@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(steps=st.lists(Step, min_size=1, max_size=25))
def test_any_sequence_keeps_the_stock_right(make_listing, make_user, steps):
    listing = make_listing(quantity="10")
    people = [make_user(email=f"p{i}-{listing.pk}@e2e.example.test") for i in range(3)]
    donor = listing.donor
    for action, who, qty in steps:
        person = people[who]
        latest = FoodRequest.objects.filter(listing=listing, recipient=person).order_by("-pk").first()
        try:
            if action == "request":
                create_request(person, listing.pk, qty)
            elif action == "expire":
                Listing.objects.filter(pk=listing.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
                expire_due_listings()
            elif action == "close":
                close_listing(donor, listing.pk)
            elif latest is None:
                continue
            elif action == "accept":
                respond(donor, latest.pk, accept=True)
            elif action == "decline":
                respond(donor, latest.pk, accept=False, reason="No")
            elif action == "cancel":
                change_status(person, latest.pk, S.CANCELLED)
            elif action == "donor_cancel":
                change_status(donor, latest.pk, S.CANCELLED)
            elif action == "collect":
                change_status(person, latest.pk, S.COLLECTED)
            elif action == "complete":
                change_status(person, latest.pk, S.COMPLETED)
            elif action == "donor_complete":
                change_status(donor, latest.pk, S.COMPLETED)
            elif action == "no_show":
                change_status(donor, latest.pk, S.NO_SHOW)
        except DomainError:
            pass  # refused moves are fine; what matters is that the numbers never break
        check_invariants(listing)
