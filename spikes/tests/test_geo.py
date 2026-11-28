import pytest
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point
from django.core.management import call_command
from django.db import IntegrityError, transaction

from geo import v2_borders
from geo.models import District, Listing


@pytest.fixture
def districts(db):
    call_command("load_districts")
    return District.objects.all()


def derived_pairs() -> set[frozenset[str]]:
    return {
        frozenset((d.name, n.name)) for d in District.objects.prefetch_related("neighbours") for n in d.neighbours.all()
    }


def test_all_25_districts_load(districts):
    assert districts.count() == 25
    assert {d.name for d in districts} == {n for pair in v2_borders.pairs() for n in pair}


def test_postgis_neighbours_match_the_corrected_v2_border_table(districts):
    derived, expected = derived_pairs(), v2_borders.corrected_pairs()
    assert len(expected) == 58
    missing = sorted(tuple(sorted(p)) for p in expected - derived)
    extra = sorted(tuple(sorted(p)) for p in derived - expected)
    assert not missing and not extra, f"missing={missing} extra={extra}"


def test_listings_order_by_real_distance(districts):
    call_command("seed_spike")
    kandy = Point(80.6337, 7.2906, srid=4326)
    ordered = list(
        Listing.objects.annotate(d=Distance("public_point", kandy)).order_by("d").values_list("district__name", flat=True)
    )
    assert ordered[0] == "Kandy" and ordered[1] == "Matale" and ordered[-1] == "Jaffna"


def test_check_constraint_stops_overselling(districts):
    call_command("seed_spike")
    listing = Listing.objects.first()
    listing.quantity_available = listing.quantity_total + 1
    with pytest.raises(IntegrityError), transaction.atomic():
        listing.save()
