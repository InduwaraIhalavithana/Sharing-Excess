"""Audit 3, fix phase 2 (M2): the "just shared" strip on Home and Find food must not read every listing."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import connection
from django.utils import timezone

from apps.listings import selectors
from apps.listings.models import Listing

ROWS = 3000


@pytest.fixture
def many_listings(donor, kandy):
    """Thousands of live listings: with a handful of rows Postgres rightly reads the whole table."""
    now = timezone.now()
    Listing.objects.bulk_create(
        [
            Listing(
                donor=donor,
                title=f"Rice {i}",
                category="cooked_meals",
                unit="portions",
                quantity_total=Decimal(10),
                quantity_available=Decimal(10),
                district=kandy,
                area="Peradeniya",
                pickup_address="12 Temple Road",
                contact_phone="0771234567",
                expires_at=now + timedelta(hours=6),
                fulfilment="pickup",
                safety_confirmed=True,
            )
            for i in range(ROWS)
        ]
    )
    with connection.cursor() as cursor:
        # created_at is set by the database on insert: the first row becomes the newest, the next one a minute older.
        cursor.execute(
            "UPDATE listings_listing "
            "SET created_at = now() - (id - (SELECT min(id) FROM listings_listing)) * interval '1 minute'"
        )
        cursor.execute("ANALYZE listings_listing")


def test_just_shared_uses_an_index_not_a_full_read(many_listings):
    """At 20,000 listings the old plan read all of them for 5 cards (22 ms, on every Home and Find food view)."""
    plan = selectors.just_shared().explain()
    assert "Seq Scan on listings_listing" not in plan, plan
    assert "Index Scan" in plan, plan


def test_just_shared_still_returns_the_newest_five_in_order(many_listings):
    shared = list(selectors.just_shared())
    assert [row.title for row in shared] == [f"Rice {i}" for i in range(5)]
