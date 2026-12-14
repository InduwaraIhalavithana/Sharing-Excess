"""Posting food, the stock facade and the nearest-first feed (v2 rules L1-L12 in docs/rules.md)."""

from datetime import timedelta

import pytest
from django.contrib.gis.geos import Point
from django.core.files.storage import default_storage
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.core.errors import DomainError, NotAllowed
from apps.geo.models import District
from apps.listings.models import Listing
from apps.listings.selectors import DistanceRanking, DistrictRanking, feed, ranking_for
from apps.listings.services import (
    ListingInput,
    StockService,
    create_listing,
    delete_listing,
    snap_to_grid,
    update_listing,
)
from apps.requests.services import create_request
from tests.unit.conftest import dec, photo

pytestmark = pytest.mark.django_db


def test_a_new_listing_is_live_at_once_with_all_its_stock(make_listing):
    listing = make_listing(quantity="12.5")
    assert listing.status == Listing.Status.ACTIVE
    assert listing.quantity_total == listing.quantity_available == dec("12.50")
    assert listing.images.count() == 1


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"safety_confirmed": False}, "safe to eat"),
        ({"quantity": "0"}, "more than 0"),
        ({"quantity": "-3"}, "more than 0"),
        ({"quantity": "lots"}, "must be a number"),
        ({"quantity": "100001"}, "more than 0"),
        ({"hours": -1}, "in the future"),
        ({"hours": 24 * 31}, "within 30 days"),
        ({"title": "   "}, "what the food is"),
        ({"category": "cars"}, "category"),
        ({"unit": "tonnes"}, "unit"),
        ({"fulfilment": "drone"}, "pickup, delivery or both"),
    ],
)
def test_posting_rules(make_listing, change, message):
    with pytest.raises(DomainError, match=message):
        make_listing(**change)


def test_prepared_time_cannot_be_in_the_future(make_listing):
    with pytest.raises(DomainError, match="preparation time"):
        make_listing(prepared_at=timezone.now() + timedelta(hours=1))


@pytest.mark.parametrize("count", [0, 4])
def test_one_to_three_photos(donor, kandy, count):
    expires = timezone.now() + timedelta(hours=3)
    data = ListingInput("Bread", "bakery", "loaves", 5, kandy, "Town", expires, "pickup", True)
    with pytest.raises(DomainError, match="photo"):
        create_listing(donor, data, [photo(f"p{i}.png") for i in range(count)])


@pytest.mark.parametrize("role", [User.Role.RECIPIENT, User.Role.NGO])
def test_only_donors_post_food(make_user, make_listing, role):
    with pytest.raises(NotAllowed):
        make_listing(owner=make_user(email=f"{role}@e2e.example.test", role=role))


def test_suspended_donors_cannot_post(make_listing, donor):
    donor.is_suspended = True
    donor.save()
    with pytest.raises(NotAllowed):
        make_listing()


def test_the_public_point_is_snapped_and_never_the_exact_spot(make_listing):
    exact = Point(80.63371, 7.29061, srid=4326)
    listing = make_listing(pickup_point=exact)
    assert listing.pickup_point.equals(exact)
    assert listing.public_point.x == pytest.approx(80.635) and listing.public_point.y == pytest.approx(7.295)
    assert listing.public_point.distance(exact) > 0


def test_snapping_keeps_nearby_points_in_the_same_cell():
    assert snap_to_grid(Point(80.6301, 7.2901)).equals(snap_to_grid(Point(80.6399, 7.2999)))


def test_without_a_pickup_point_the_map_uses_the_district_centre(make_listing, kandy):
    assert make_listing().public_point.equals(kandy.centroid)


def test_the_database_refuses_impossible_stock(make_listing):
    listing = make_listing(quantity="5")
    with pytest.raises(IntegrityError), transaction.atomic():
        Listing.objects.filter(pk=listing.pk).update(quantity_available=dec(6))
    with pytest.raises(IntegrityError), transaction.atomic():
        Listing.objects.filter(pk=listing.pk).update(quantity_available=dec(-1))


def test_hold_and_release_keep_status_in_step(make_listing):
    listing = make_listing(quantity="2")
    StockService.hold(listing, dec(2))
    assert listing.status == Listing.Status.SOLD_OUT and listing.quantity_available == 0
    StockService.release(listing, dec(1))
    assert listing.status == Listing.Status.ACTIVE and listing.quantity_available == 1
    StockService.release(listing, dec(5))
    assert listing.quantity_available == listing.quantity_total  # never above the total


def test_cannot_hold_more_than_is_left(make_listing):
    listing = make_listing(quantity="3")
    with pytest.raises(DomainError, match="Only 3 portions left"):
        StockService.hold(listing, dec(4))


def test_a_closed_listing_stays_closed_whatever_the_stock(make_listing):
    listing = make_listing()
    listing.status = Listing.Status.CLOSED
    StockService.refresh_status(listing)
    assert listing.status == Listing.Status.CLOSED


def test_the_total_can_change_but_never_below_what_is_held(make_listing, recipient):
    listing = make_listing(quantity="10")
    create_request(recipient, listing.pk, 4)
    with pytest.raises(DomainError, match="cannot be lower"):
        update_listing(listing.donor, listing.pk, quantity_total="3")
    listing = update_listing(listing.donor, listing.pk, quantity_total="6")
    assert (listing.quantity_total, listing.quantity_available) == (dec(6), dec(2))


def test_only_the_donor_edits_and_closed_listings_are_frozen(make_listing, recipient):
    listing = make_listing()
    with pytest.raises(NotAllowed):
        update_listing(recipient, listing.pk, title="Mine now")
    Listing.objects.filter(pk=listing.pk).update(status=Listing.Status.CLOSED)
    with pytest.raises(DomainError, match="closed"):
        update_listing(listing.donor, listing.pk, title="Again")


def test_editing_checks_the_same_rules(make_listing):
    listing = make_listing()
    with pytest.raises(DomainError, match="within 30 days"):
        update_listing(listing.donor, listing.pk, expires_at=timezone.now() + timedelta(days=40))
    with pytest.raises(DomainError, match="what the food is"):
        update_listing(listing.donor, listing.pk, title=" ")
    with pytest.raises(ValueError, match="not editable"):
        update_listing(listing.donor, listing.pk, donor_id=1)
    assert update_listing(listing.donor, listing.pk, title=" Hoppers ").title == "Hoppers"


def test_food_nobody_asked_for_can_be_deleted(make_listing):
    listing = make_listing()
    delete_listing(listing.donor, listing.pk)
    assert not Listing.objects.filter(pk=listing.pk).exists()


def test_food_with_requests_must_be_closed_instead(make_listing, recipient):
    listing = make_listing()
    create_request(recipient, listing.pk, 1)
    with pytest.raises(DomainError, match="Close the listing instead"):
        delete_listing(listing.donor, listing.pk)


def test_the_admin_can_delete_any_listing_and_it_is_logged(make_listing, recipient, admin_user):
    from apps.core.models import AuditLog

    listing = make_listing()
    create_request(recipient, listing.pk, 1)
    delete_listing(admin_user, listing.pk)
    assert not Listing.objects.filter(pk=listing.pk).exists()
    assert AuditLog.objects.filter(action="listing.delete", actor=admin_user).exists()


def test_others_cannot_delete(make_listing, recipient):
    with pytest.raises(NotAllowed):
        delete_listing(recipient, make_listing().pk)


# ---------- the feed: nearest first ----------


def _district(name: str) -> District:
    return District.objects.get(name=name)


def test_own_district_then_neighbours_then_the_rest_then_soonest_expiry(make_listing, kandy):
    far = make_listing(district=_district("Jaffna"), hours=1, title="far")
    near_late = make_listing(district=_district("Matale"), hours=5, title="near-late")
    near_soon = make_listing(district=_district("Matale"), hours=2, title="near-soon")
    home = make_listing(district=kandy, hours=9, title="home")
    order = [x.title for x in feed(DistrictRanking(kandy))]
    assert order == [home.title, near_soon.title, near_late.title, far.title]


def test_without_a_district_soonest_expiry_comes_first(make_listing):
    later = make_listing(hours=8)
    sooner = make_listing(hours=2)
    assert list(feed(DistrictRanking(None))) == [sooner, later]


def test_with_a_location_the_closest_food_comes_first(make_listing):
    kandy_pt = Point(80.6337, 7.2906, srid=4326)
    make_listing(pickup_point=Point(79.8612, 6.9271, srid=4326), title="colombo")
    make_listing(pickup_point=Point(80.6400, 7.3000, srid=4326), title="kandy")
    assert [x.title for x in feed(DistanceRanking(kandy_pt))] == ["kandy", "colombo"]
    assert [x.title for x in feed(DistanceRanking(kandy_pt, radius_km=20))] == ["kandy"]


def test_the_feed_hides_expired_closed_and_fully_requested_food(make_listing, recipient):
    shown = make_listing(title="shown")
    expired = make_listing(title="expired")
    Listing.objects.filter(pk=expired.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
    closed = make_listing(title="closed")
    Listing.objects.filter(pk=closed.pk).update(status=Listing.Status.CLOSED)
    gone = make_listing(title="gone", quantity="1")
    create_request(recipient, gone.pk, 1)
    assert [x.title for x in feed(DistrictRanking(None))] == [shown.title]


def test_feed_filters(make_listing, kandy):
    make_listing(category="bakery", fulfilment="delivery", title="bread")
    make_listing(category="cooked_meals", fulfilment="both", title="curry")
    make_listing(category="cooked_meals", fulfilment="pickup", district=_district("Galle"), title="galle")
    ranking = DistrictRanking(kandy)
    assert {x.title for x in feed(ranking, category="bakery")} == {"bread"}
    assert {x.title for x in feed(ranking, fulfilment="delivery")} == {"bread", "curry"}
    assert {x.title for x in feed(ranking, fulfilment="both")} == {"curry"}
    assert {x.title for x in feed(ranking, district=kandy)} == {"bread", "curry"}


def test_ranking_choice(kandy):
    assert isinstance(ranking_for(point=Point(80, 7, srid=4326), district=kandy), DistanceRanking)
    assert isinstance(ranking_for(point=None, district=kandy), DistrictRanking)


def test_deleting_food_removes_its_photos_and_thumbnails(make_listing):
    listing = make_listing()
    image = listing.images.get()
    names = [image.image.name, image.thumbnail.name]
    assert all(name and default_storage.exists(name) for name in names)
    delete_listing(listing.donor, listing.pk)
    assert [name for name in names if default_storage.exists(name)] == []
