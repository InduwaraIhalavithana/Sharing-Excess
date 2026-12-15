"""Phase 3: the public website. Pages, filters, the request flow, privacy of contact details, SEO files."""

import json
import re
from datetime import timedelta

import pytest
from django.contrib.gis.geos import Point
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.core.validators import validate_email
from django.template import Context, Template
from django.test import RequestFactory
from django.utils import timezone, translation

from apps.accounts.models import User
from apps.core.templatetags.site import ago, duration_text, left, when
from apps.events.models import CommunityEvent, EventSignup, EventSubscriber
from apps.events.services import EventInput, create_event
from apps.listings.models import Listing
from apps.organisations.models import NgoProfile
from apps.pages.models import ContactMessage
from apps.requests.models import FoodRequest
from apps.requests.services import create_request, respond

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()  # rate limits and the cached sitemap start empty in every test


def html(response) -> str:
    return response.content.decode()


def results(response) -> str:
    """Only the results list of find food (the "Just shared" column lists every new listing)."""
    page = html(response)
    start = page.index('id="results"')
    end = page.find('class="stack rail-right"', start)
    return page[start : end if end != -1 else None]


# ---------- every page opens in every language ----------


@pytest.mark.parametrize("lang", ["en", "si", "ta"])
def test_every_public_page_opens(client, lang, make_listing, make_ngo, kandy, donor):
    listing = make_listing()
    ngo = make_ngo()
    event = create_event(
        ngo, EventInput("Rice drive", "food_drive", kandy, "Town hall", timezone.now() + timedelta(days=1))
    )
    for path in [
        "/",
        "/food/",
        "/food/?view=map",
        f"/food/{listing.pk}/",
        "/events/",
        f"/events/{event.pk}/",
        "/ngos/",
        f"/ngos/{ngo.ngo_profile.pk}/",
        f"/people/{donor.pk}/",
        "/about/",
        "/contact/",
        "/privacy/",
        "/terms/",
    ]:
        response = client.get(f"/{lang}{path}")
        assert response.status_code == 200, path


def test_unknown_pages_get_the_site_404(client):
    response = client.get("/en/no-such-page/")
    assert response.status_code == 404 and "This page isn" in html(response)


def test_the_500_page_needs_nothing_but_the_template(rf):
    from apps.core.views import server_error

    response = server_error(rf.get("/"))
    assert response.status_code == 500 and "Something went wrong" in html(response)


# ---------- find food ----------


def test_find_food_ranks_the_chosen_district_first(client, make_listing, kandy):
    from apps.geo.models import District

    make_listing(district=District.objects.get(name="Jaffna"), title="Far away", hours=1)
    make_listing(district=kandy, title="Close by", hours=9)
    page = results(client.get("/en/food/?near=kandy"))
    assert page.index("Close by") < page.index("Far away")
    assert "Your district" in page


def test_signed_in_people_start_from_their_own_district(client, make_listing, recipient, kandy):
    from apps.geo.models import District

    make_listing(district=District.objects.get(name="Galle"), title="Galle food", hours=1)
    make_listing(district=kandy, title="Kandy food", hours=9)
    client.force_login(recipient)
    page = results(client.get("/en/food/"))
    assert page.index("Kandy food") < page.index("Galle food")


def test_search_finds_words_and_word_starts(client, make_listing):
    make_listing(title="Fresh bread loaves", category="bakery")
    make_listing(title="Rice and curry")
    assert "Fresh bread" in results(client.get("/en/food/?q=bre")) and "Rice and curry" not in results(
        client.get("/en/food/?q=bre")
    )
    assert "Rice and curry" in results(client.get("/en/food/?q=rice curry"))
    assert client.get("/en/food/?q=%27%3A*%26!(").status_code == 200  # query syntax in the box cannot break search


def test_search_works_in_sinhala(client, make_listing):
    make_listing(title="කිරිබත් සහ ලුණු මිරිස්")
    assert "කිරිබත්" in results(client.get("/si/food/?q=කිරි"))


def test_category_and_fulfilment_filters(client, make_listing):
    make_listing(title="Bread", category="bakery", fulfilment="delivery")
    make_listing(title="Curry", category="cooked_meals", fulfilment="pickup")
    assert "Curry" not in results(client.get("/en/food/?category=bakery"))
    assert "Bread" not in results(client.get("/en/food/?fulfilment=pickup"))
    assert "Bread" in results(client.get("/en/food/?category=bakery&category=cooked_meals&fulfilment=delivery"))


def test_location_sorts_by_distance_and_radius_needs_a_location(client, make_listing):
    make_listing(title="Colombo food", pickup_point=Point(79.86, 6.93, srid=4326))
    make_listing(title="Kandy food", pickup_point=Point(80.64, 7.30, srid=4326))
    page = results(client.get("/en/food/?lat=7.29&lng=80.63"))
    assert page.index("Kandy food") < page.index("Colombo food") and " km</span>" in page
    near = results(client.get("/en/food/?lat=7.29&lng=80.63&radius=25"))
    assert "Colombo food" not in near
    assert "Colombo food" in results(client.get("/en/food/?radius=25"))  # no location: the radius is ignored
    assert "Colombo food" in results(client.get("/en/food/?lat=51.5&lng=-0.1&radius=5"))  # outside Sri Lanka: ignored


def test_filters_update_only_the_results_with_htmx(client, make_listing):
    make_listing()
    page = html(client.get("/en/food/?q=rice", HTTP_HX_REQUEST="true", HTTP_HX_TARGET="results"))
    assert page.lstrip().startswith('<div id="results"') and "<html" not in page


def test_more_results_load_as_a_fragment(client, make_listing):
    for i in range(30):
        make_listing(title=f"Meal {i}")
    first = html(client.get("/en/food/"))
    assert 'id="more-2"' in first
    more = html(client.get("/en/food/?page=2", HTTP_HX_REQUEST="true", HTTP_HX_TARGET="more-2"))
    assert more.count('class="food"') == 6 and "<html" not in more and 'id="more-3"' not in more


def test_the_map_shows_grid_points_never_the_exact_place(client, make_listing):
    exact = Point(80.63371, 7.29061, srid=4326)
    make_listing(pickup_point=exact)
    page = html(client.get("/en/food/?view=map"))
    points = json.loads(
        re.search(r'<script id="map-points" type="application/json">(.*?)</script>', page, re.S).group(1)
    )
    assert points and (points[0]["lat"], points[0]["lng"]) == (pytest.approx(7.295), pytest.approx(80.635))
    assert "7.29061" not in page and "80.63371" not in page


# ---------- the listing page and requesting food ----------


def test_guests_see_no_contact_details_and_are_asked_to_sign_in(client, make_listing):
    listing = make_listing()
    page = html(client.get(f"/en/food/{listing.pk}/"))
    assert "12 Temple Road" not in page and "0771234567" not in page
    assert f"/en/accounts/login/?next=/en/food/{listing.pk}/" in page


def test_requesting_needs_a_sign_in(client, make_listing):
    listing = make_listing()
    response = client.post(f"/en/food/{listing.pk}/request/", {"quantity": "1"})
    assert response.status_code == 302 and "/accounts/login/" in response["Location"]
    assert not FoodRequest.objects.exists()


def test_a_recipient_requests_and_sees_it_held(client, make_listing, recipient):
    listing = make_listing(quantity="10")
    client.force_login(recipient)
    response = client.post(
        f"/en/food/{listing.pk}/request/", {"quantity": "3", "message": "Thanks", "idempotency_key": "k1"}
    )
    assert response.status_code == 302 and response["Location"] == f"/en/food/{listing.pk}/"
    page = html(client.get(response["Location"]))
    assert "3 portions held for you" in page and "Held for you. The donor" in page
    assert "12 Temple Road" not in page  # not until the donor accepts


def test_a_double_submit_makes_one_request(client, make_listing, recipient):
    listing = make_listing(quantity="10")
    client.force_login(recipient)
    for _ in range(2):
        client.post(f"/en/food/{listing.pk}/request/", {"quantity": "2", "idempotency_key": "same"})
    assert FoodRequest.objects.count() == 1


def test_htmx_request_returns_the_updated_panel_with_its_message(client, make_listing, recipient):
    listing = make_listing(quantity="10")
    client.force_login(recipient)
    page = html(client.post(f"/en/food/{listing.pk}/request/", {"quantity": "2"}, HTTP_HX_REQUEST="true"))
    assert page.lstrip().startswith('<div id="request-panel"') and "Held for you." in page
    error = html(client.post(f"/en/food/{listing.pk}/request/", {"quantity": "50"}, HTTP_HX_REQUEST="true"))
    assert "already have an open request" in error


def test_errors_come_back_as_messages_without_htmx(client, make_listing, recipient):
    listing = make_listing(quantity="2")
    client.force_login(recipient)
    response = client.post(f"/en/food/{listing.pk}/request/", {"quantity": "5"}, follow=True)
    assert "Only 2 portions left." in html(response)


def test_contact_details_appear_for_the_accepted_recipient_only(client, make_listing, recipient, make_user):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    respond(listing.donor, request.pk, accept=True)
    client.force_login(recipient)
    page = html(client.get(f"/en/food/{listing.pk}/"))
    assert "12 Temple Road" in page and "0771234567" in page
    client.force_login(make_user(email="other@e2e.example.test"))
    other = html(client.get(f"/en/food/{listing.pk}/"))
    assert "12 Temple Road" not in other and "0771234567" not in other


def test_cancelling_from_the_listing_page(client, make_listing, recipient):
    listing = make_listing(quantity="5")
    request = create_request(recipient, listing.pk, 2)
    client.force_login(recipient)
    client.post(f"/en/food/{listing.pk}/requests/{request.pk}/cancel/", {"confirm": "yes"})
    request.refresh_from_db()
    assert request.status == FoodRequest.Status.CANCELLED
    listing.refresh_from_db()
    assert listing.quantity_available == 5


def test_closed_listings_are_hidden_except_from_their_donor(client, make_listing):
    listing = make_listing()
    Listing.objects.filter(pk=listing.pk).update(status=Listing.Status.CLOSED)
    assert client.get(f"/en/food/{listing.pk}/").status_code == 404
    client.force_login(listing.donor)
    assert client.get(f"/en/food/{listing.pk}/").status_code == 200


def test_food_past_its_expiry_shows_as_expired_before_the_sweep(client, make_listing, recipient):
    listing = make_listing()
    Listing.objects.filter(pk=listing.pk).update(expires_at=timezone.now() - timedelta(minutes=5))
    client.force_login(recipient)
    page = html(client.get(f"/en/food/{listing.pk}/"))
    assert "This food has expired." in page and "Request food</button>" not in page


def test_the_donor_and_pending_ngos_get_the_right_message(client, make_listing, make_ngo):
    listing = make_listing()
    client.force_login(listing.donor)
    assert "This is your listing." in html(client.get(f"/en/food/{listing.pk}/"))
    client.force_login(make_ngo(status=NgoProfile.Status.PENDING))
    assert "once the admin approves it" in html(client.get(f"/en/food/{listing.pk}/"))


def test_stock_line_for_polling(client, make_listing):
    listing = make_listing(quantity="7")
    page = html(client.get(f"/en/food/{listing.pk}/stock/"))
    assert '<b class="num">7</b>' in page and "every 60s" in page


# ---------- events, NGOs, profiles ----------


def test_join_and_leave_an_event(client, make_ngo, kandy, recipient):
    event = create_event(
        make_ngo(), EventInput("Drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1))
    )
    client.force_login(recipient)
    assert "You have joined" in html(client.post(f"/en/events/{event.pk}/join/", follow=True))
    assert EventSignup.objects.filter(event=event, user=recipient).exists()
    client.post(f"/en/events/{event.pk}/leave/")
    assert not EventSignup.objects.exists()


def test_event_page_has_structured_data(client, make_ngo, kandy):
    event = create_event(
        make_ngo(), EventInput("Drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1))
    )
    page = html(client.get(f"/en/events/{event.pk}/"))
    data = json.loads(re.search(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S).group(1))
    assert data["@type"] == "Event" and data["name"] == "Drive"


def test_event_filters(client, make_ngo, kandy):
    from apps.geo.models import District

    ngo = make_ngo()
    create_event(ngo, EventInput("Kandy drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1)))
    create_event(
        ngo,
        EventInput(
            "Galle class", "workshop", District.objects.get(name="Galle"), "Library", timezone.now() + timedelta(days=2)
        ),
    )
    assert "Galle class" not in html(client.get("/en/events/?district=kandy"))
    assert "Kandy drive" not in html(client.get("/en/events/?type=workshop"))


def test_subscribing_to_event_emails(client):
    client.post("/en/events/subscribe/", {"email": "Fan@Example.com"})
    assert EventSubscriber.objects.get().email == "fan@example.com"
    client.post("/en/events/subscribe/", {"email": "bot@example.com", "website": "spam"})
    assert EventSubscriber.objects.count() == 1  # the honeypot catches bots
    for i in range(6):
        client.post("/en/events/subscribe/", {"email": f"p{i}@example.com"})
    assert EventSubscriber.objects.count() == 5  # five an hour per address


def test_ngo_directory_lists_approved_ngos_only(client, make_ngo):
    approved = make_ngo(org_name="Approved Bank")
    pending = make_ngo(email="p@e2e.example.test", org_name="Pending Bank", status=NgoProfile.Status.PENDING)
    page = html(client.get("/en/ngos/"))
    assert "Approved Bank" in page and "Pending Bank" not in page
    assert approved.email not in page
    assert client.get(f"/en/ngos/{pending.ngo_profile.pk}/").status_code == 404
    assert "Approved Bank" not in html(client.get("/en/ngos/?q=pending"))


def test_profiles_show_no_contact_details(client, donor, make_listing):
    make_listing(title="Donor's curry")
    page = html(client.get(f"/en/people/{donor.pk}/"))
    assert "Dana Donor" in page and "Donor&#x27;s curry" in page and donor.email not in page


def test_admin_and_suspended_profiles_are_hidden_and_ngos_redirect(client, admin_user, recipient, make_ngo):
    assert client.get(f"/en/people/{admin_user.pk}/").status_code == 404
    User.objects.filter(pk=recipient.pk).update(is_suspended=True)
    assert client.get(f"/en/people/{recipient.pk}/").status_code == 404
    ngo = make_ngo()
    assert client.get(f"/en/people/{ngo.pk}/")["Location"] == f"/en/ngos/{ngo.ngo_profile.pk}/"


# ---------- home, contact ----------


def test_home_shows_live_numbers_and_the_map_data(client, make_listing, kandy):
    make_listing()
    page = html(client.get("/en/"))
    data = re.search(r'data-food-by-district="([^"]+)"', page).group(1).replace("&quot;", '"')
    assert json.loads(data) == {"kandy": 1}
    assert "Rice and curry" in page


def test_home_shows_an_event_happening_now(client, make_ngo, kandy):
    event = create_event(
        make_ngo(), EventInput("Kitchen", "distribution", kandy, "Lake", timezone.now() + timedelta(hours=1))
    )
    CommunityEvent.objects.filter(pk=event.pk).update(
        starts_at=timezone.now() - timedelta(minutes=30), ends_at=timezone.now() + timedelta(hours=1)
    )
    assert "Happening now" in html(client.get("/en/"))


def test_contact_form_validates_saves_and_limits(client):
    page = html(client.post("/en/contact/", {"name": "", "email": "nope", "message": "hi"}))
    assert "Tell us your name." in page and "Enter a valid email address." in page and "Write a little more" in page
    response = client.post(
        "/en/contact/", {"name": "Ravi", "email": "ravi@example.com", "message": "The map is lovely, thanks!"}
    )
    assert response.status_code == 302 and ContactMessage.objects.count() == 1
    client.post("/en/contact/", {"name": "Bot", "email": "b@example.com", "message": "Buy now buy now", "website": "x"})
    assert ContactMessage.objects.count() == 1
    for _ in range(5):
        client.post("/en/contact/", {"name": "Ravi", "email": "ravi@example.com", "message": "Another long message"})
    assert ContactMessage.objects.count() == 5


# ---------- SEO ----------


def test_sitemap_lists_pages_in_three_languages(client, make_listing):
    listing = make_listing()
    xml = html(client.get("/sitemap.xml"))
    assert f"/en/food/{listing.pk}/" in xml and f"/si/food/{listing.pk}/" in xml and 'hreflang="ta"' in xml
    assert "example.com" not in xml  # the real host, not the sites framework default


def test_robots_points_to_the_sitemap_and_keeps_out_of_accounts(client):
    text = html(client.get("/robots.txt"))
    assert "Sitemap: http://testserver/sitemap.xml" in text and "Disallow: /*/accounts/" in text


def test_pages_have_canonical_and_open_graph_tags(client, make_listing):
    listing = make_listing()
    page = html(client.get(f"/en/food/{listing.pk}/"))
    assert f'<link rel="canonical" href="http://testserver/en/food/{listing.pk}/">' in page
    assert '<meta property="og:title" content="Rice and curry">' in page and 'og:locale" content="en_GB"' in page


# ---------- dates, countdowns and the query tag ----------


def test_dates_in_three_languages():
    moment = timezone.make_aware(timezone.datetime(2026, 12, 5, 15, 30))
    with translation.override("en"):
        assert when(moment, "datetime") == "Saturday, 5 December 2026 · 3:30 PM"
        assert when(moment, "month") == "Dec" and when(moment, "day") == "5 December"
    with translation.override("si"):
        assert when(moment, "date") == "දෙසැම්බර් 5, සෙනසුරාදා" and when(moment, "time") == "ප.ව. 3:30"
    with translation.override("ta"):
        assert "டிசம்பர்" in when(moment, "datetime") and when(None) == ""


def test_countdowns_and_ages():
    with translation.override("en"):
        assert duration_text(-1) == "Expired"
        assert duration_text(90061) == "1d 1h" and duration_text(3700) == "1h 01m" and duration_text(65) == "1m 05s"
        now = timezone.now()
        assert left(now + timedelta(hours=2, minutes=1)).startswith("2h")
        assert ago(now) == "just now" and ago(now - timedelta(minutes=5)) == "5m ago"
        assert ago(now - timedelta(hours=3)) == "3h ago" and ago(now - timedelta(days=2)) == "2d ago"
    with translation.override("si"):
        assert duration_text(3700) == "පැය 1 මි. 01"


def test_query_tag_keeps_filters_and_replaces_keys():
    request = RequestFactory().get("/en/food/?q=rice&category=bakery&category=dairy_eggs&page=3")
    out = Template('{% query page=4 %}|{% query view="map" page=None %}').render(Context({"request": request}))
    first, second = out.split("|")
    assert "page=4" in first and first.count("category=") == 2 and "q=rice" in first
    assert "page" not in second and "view=map" in second


# ---------- demo data ----------


def test_demo_seed_only_runs_in_development(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_demo")


def test_demo_seed_adds_and_clears_its_own_accounts(settings):
    settings.DEBUG = True
    call_command("seed_demo", verbosity=0)
    demo = User.objects.filter(email__endswith="@demo.example.test")
    assert demo.count() == 10 and not any(u.has_usable_password() for u in demo)
    assert Listing.objects.count() == 26 and CommunityEvent.objects.count() == 4
    call_command("seed_demo", "--clear", verbosity=0)
    assert not User.objects.filter(email__endswith="@demo.example.test").exists() and not Listing.objects.exists()


# ---------- help and page tours ----------


def test_every_page_tour_belongs_to_a_real_page():
    """A renamed page would silently lose its tour."""
    from django.urls import NoReverseMatch, reverse

    from apps.pages.tours import TOURS

    for name in TOURS:
        for args in ([], [1]):
            try:
                assert reverse(name, args=args)
                break
            except NoReverseMatch:
                continue
        else:
            pytest.fail(f"{name} is not a page")


def test_pages_carry_a_tour_and_the_help_button(client):
    for path in ("/en/", "/en/help/", "/en/no-such-page/"):
        page = html(client.get(path))
        assert 'id="tour-steps"' in page and "help-button" in page, path


def test_help_page_links_tours_for_the_person(client, donor):
    assert "/en/food/new/?tour=1" not in html(client.get("/en/help/"))
    client.force_login(donor)
    assert "/en/food/new/?tour=1" in html(client.get("/en/help/"))


@pytest.mark.parametrize("key", ["", "BTestPublicKey"])
def test_the_push_step_of_the_settings_tour_has_a_target_only_with_keys(client, donor, settings, key):
    settings.VAPID_PUBLIC_KEY = key
    client.force_login(donor)
    assert ('id="push"' in html(client.get("/en/settings/"))) is bool(key)


def test_there_is_no_sign_in_by_emailed_code(client):
    assert "login/code" not in client.get("/en/accounts/login/").content.decode()
    assert client.get("/en/accounts/login/code/").status_code == 404


# ---------- ordinary bad input is refused, never a server error ----------


def test_a_quantity_that_is_not_a_number_is_refused(client, make_listing, recipient):
    listing = make_listing()
    client.force_login(recipient)
    response = client.post(f"/en/food/{listing.pk}/request/", {"quantity": "NaN"}, follow=True)
    assert response.status_code == 200 and "Quantity must be a number." in response.content.decode()
    assert not listing.requests.exists()


def test_a_too_long_email_is_refused_on_the_contact_page(client, db):
    email = "a" * 64 + "@" + ".".join(["b" * 63] * 3) + "." + "c" * 40 + ".lk"
    validate_email(email)  # passes Django's validator, but the column holds 254
    response = client.post("/en/contact/", {"name": "Nimal", "email": email, "message": "A long enough message."})
    assert response.status_code == 200 and "Enter a valid email address." in response.content.decode()
    assert not ContactMessage.objects.exists()
