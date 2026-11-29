"""Real concurrency: separate database connections asking for the same food at the same moment (NFR-3)."""

import threading
from decimal import Decimal

import pytest
from django.db import connection

from apps.core.errors import DomainError
from apps.listings.models import Listing
from apps.requests.models import FoodRequest
from apps.requests.services import create_request

pytestmark = pytest.mark.django_db(transaction=True)


def run_together(jobs):
    barrier = threading.Barrier(len(jobs))
    results: list[object] = []
    lock = threading.Lock()

    def wrap(job):
        try:
            barrier.wait()
            outcome = job()
        except Exception as exc:  # the outcome is what the test inspects
            outcome = exc
        finally:
            connection.close()
        with lock:
            results.append(outcome)

    threads = [threading.Thread(target=wrap, args=(job,)) for job in jobs]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    return results


def test_two_people_and_the_last_portion_exactly_one_gets_it(make_listing, make_user):
    listing = make_listing(quantity="1")
    a = make_user(email="a@e2e.example.test")
    b = make_user(email="b@e2e.example.test")
    results = run_together([lambda: create_request(a, listing.pk, 1), lambda: create_request(b, listing.pk, 1)])
    won = [r for r in results if isinstance(r, FoodRequest)]
    lost = [r for r in results if isinstance(r, DomainError)]
    assert len(won) == 1 and len(lost) == 1
    listing.refresh_from_db()
    assert listing.quantity_available == 0 and listing.status == Listing.Status.SOLD_OUT


def test_many_people_never_oversell(make_listing, make_user):
    listing = make_listing(quantity="5")
    people = [make_user(email=f"r{i}@e2e.example.test") for i in range(12)]
    results = run_together([lambda p=p: create_request(p, listing.pk, 1) for p in people])
    assert sum(isinstance(r, FoodRequest) for r in results) == 5
    listing.refresh_from_db()
    assert listing.quantity_available == Decimal(0)
    assert FoodRequest.objects.filter(listing=listing).count() == 5


def test_the_same_double_click_from_two_tabs_makes_one_request(make_listing, recipient):
    listing = make_listing(quantity="10")
    results = run_together([lambda: create_request(recipient, listing.pk, 2, idempotency_key="same-form")] * 2)
    assert all(isinstance(r, FoodRequest) for r in results), results
    assert len({r.pk for r in results}) == 1  # type: ignore[attr-defined]
    listing.refresh_from_db()
    assert listing.quantity_available == Decimal(8)
