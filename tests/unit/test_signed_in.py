"""Phase 4: signed-in areas. Dashboards, posting food, answering requests, handovers, ratings, NGO events,
notifications, reports, feedback, settings, the admin dashboard and the first-run tours."""

import io
import re
from datetime import timedelta

import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from apps.events.models import CommunityEvent
from apps.events.services import EventInput, create_event, join_event
from apps.feedback.models import Feedback
from apps.listings.models import Listing, ListingImage
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.organisations.models import NgoProfile
from apps.ratings.models import Rating
from apps.reports.models import Report
from apps.requests.models import FoodRequest
from apps.requests.services import change_status, create_request, respond
from tests.unit.conftest import photo

pytestmark = pytest.mark.django_db
S = FoodRequest.Status


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()


def html(response) -> str:
    return response.content.decode()


def jpeg_with_gps() -> SimpleUploadedFile:
    """A photo carrying EXIF (as phones add, often with GPS); the server must strip it."""
    image = Image.new("RGB", (2400, 1800), (200, 120, 40))
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"  # Make
    exif.get_ifd(0x8825)[2] = (7.0, 17.0, 0.0)  # GPS latitude
    buf = io.BytesIO()
    image.save(buf, "JPEG", exif=exif)
    return SimpleUploadedFile("phone.jpg", buf.getvalue(), content_type="image/jpeg")


def future(hours: int = 6) -> str:
    return (timezone.localtime() + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M")


def post_data(kandy, **extra) -> dict:
    data = {
        "title": "Rice and curry",
        "category": "cooked_meals",
        "quantity": "10",
        "unit": "portions",
        "expires_at": future(),
        "fulfilment": "pickup",
        "district": kandy.pk,
        "area": "Peradeniya",
        "pickup_address": "12 Temple Road",
        "contact_phone": "0771234567",
        "safety_confirmed": "on",
        "pickup_lat": "7.2906",
        "pickup_lng": "80.6337",
    }
    data.update(extra)
    return data


# ---------- who can open what ----------


@pytest.mark.parametrize(
    "path",
    [
        "/en/dashboard/",
        "/en/requests/",
        "/en/notifications/",
        "/en/settings/",
        "/en/feedback/",
        "/en/food/new/",
        "/en/events/new/",
    ],
)
def test_signed_in_pages_ask_guests_to_sign_in(client, path):
    response = client.get(path)
    assert response.status_code == 302 and "/accounts/login/" in response["Location"]


def test_signing_in_lands_on_the_dashboard(client, recipient):
    response = client.post("/en/accounts/login/", {"login": recipient.email, "password": "throwaway-pass-123"})
    assert response["Location"] == "/en/dashboard/"


def test_only_donors_post_food(client, recipient):
    client.force_login(recipient)
    assert client.get("/en/food/new/").status_code == 403


def test_the_admin_goes_to_the_admin_panel(client, admin_user):
    client.force_login(admin_user)
    assert client.get("/en/dashboard/")["Location"] == "/en/admin/"


# ---------- donors ----------


def test_posting_food_with_photos_strips_location_data(client, donor, kandy):
    client.force_login(donor)
    assert client.get("/en/food/new/").status_code == 200
    response = client.post("/en/food/new/", {**post_data(kandy), "photos": [jpeg_with_gps(), photo("b.png")]})
    listing = Listing.objects.get()
    assert response["Location"] == f"/en/food/{listing.pk}/"
    assert listing.pickup_point.y == pytest.approx(7.2906) and listing.public_point.y == pytest.approx(7.295)
    first = ListingImage.objects.get(listing=listing, position=1)
    with Image.open(first.image.path) as img:
        assert img.format == "WEBP" and max(img.size) == 1600 and not img.getexif()
    with Image.open(first.thumbnail.path) as thumb:
        assert max(thumb.size) == 640


def test_posting_food_needs_a_photo_and_a_real_photo(client, donor, kandy):
    client.force_login(donor)
    page = html(client.post("/en/food/new/", post_data(kandy)))
    assert "Add at least one photo of the food." in page
    fake = SimpleUploadedFile("food.jpg", b"not an image", content_type="image/jpeg")
    page = html(client.post("/en/food/new/", {**post_data(kandy), "photos": [fake]}))
    assert not Listing.objects.exists() and "not a photo we can read" in page


def test_posting_food_checks_expiry_and_safety(client, donor, kandy):
    client.force_login(donor)
    page = html(client.post("/en/food/new/", {**post_data(kandy, expires_at=future(-2)), "photos": [photo()]}))
    assert "in the future" in page
    data = post_data(kandy)
    data.pop("safety_confirmed")
    assert "This field is required." in html(client.post("/en/food/new/", {**data, "photos": [photo()]}))
    assert not Listing.objects.exists()


def test_editing_a_listing_and_its_photos(client, make_listing, recipient):
    listing = make_listing(quantity="10")
    create_request(recipient, listing.pk, 4)
    client.force_login(listing.donor)
    form = {
        "title": "Rice and dhal",
        "quantity_total": "3",
        "expires_at": future(),
        "fulfilment": "both",
        "description": "",
        "area": "Peradeniya",
        "pickup_address": "12 Temple Road",
        "contact_phone": "077",
    }
    assert "cannot be lower" in html(client.post(f"/en/food/{listing.pk}/edit/", form))
    client.post(f"/en/food/{listing.pk}/edit/", {**form, "quantity_total": "8"})
    listing.refresh_from_db()
    assert listing.title == "Rice and dhal" and listing.quantity_available == 4
    client.post(f"/en/food/{listing.pk}/photos/", {"photo": photo("c.png")})
    assert listing.images.count() == 2
    client.post(f"/en/food/{listing.pk}/photos/{listing.images.first().pk}/remove/")
    assert listing.images.count() == 1
    client.post(f"/en/food/{listing.pk}/photos/{listing.images.first().pk}/remove/")
    assert listing.images.count() == 1  # the last photo stays


def test_others_cannot_edit_or_close(client, make_listing, make_user):
    listing = make_listing()
    client.force_login(make_user(email="d2@e2e.example.test", role="donor"))
    assert client.get(f"/en/food/{listing.pk}/edit/").status_code == 404
    client.post(f"/en/food/{listing.pk}/close/")
    listing.refresh_from_db()
    assert listing.status == Listing.Status.ACTIVE


def test_closing_from_the_edit_page(client, make_listing, recipient):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    client.force_login(listing.donor)
    client.post(f"/en/food/{listing.pk}/close/", {"reason": "All gone"})
    listing.refresh_from_db()
    request.refresh_from_db()
    assert listing.status == Listing.Status.CLOSED and request.status == S.DECLINED


def test_donor_dashboard_shows_waiting_requests_and_numbers(client, make_listing, recipient):
    listing = make_listing()
    create_request(recipient, listing.pk, 2, message="For my family")
    client.force_login(listing.donor)
    page = html(client.get("/en/dashboard/"))
    assert "Ravi Recipient asks for 2 portions of Rice and curry" in page and "For my family" in page
    assert 'data-tour-target="incoming"' in page and "listings live" in page
    partial = html(client.get("/en/dashboard/", HTTP_HX_REQUEST="true", HTTP_HX_TARGET="incoming"))
    assert partial.lstrip().startswith('<div id="incoming"') and "<html" not in partial


def test_accepting_and_declining_from_the_pages(client, make_listing, recipient, make_ngo):
    listing = make_listing(quantity="10")
    first = create_request(recipient, listing.pk, 2)
    second = create_request(make_ngo(), listing.pk, 3)
    client.force_login(listing.donor)
    response = client.post(f"/en/requests/{first.pk}/answer/", {"decision": "accept", "next": "/en/dashboard/"})
    assert response["Location"] == "/en/dashboard/"
    client.post(f"/en/requests/{second.pk}/answer/", {"decision": "decline", "reason": ""})
    second.refresh_from_db()
    assert second.status == S.PENDING  # a decline needs a reason
    client.post(f"/en/requests/{second.pk}/answer/", {"decision": "decline", "reason": "Promised already"})
    first.refresh_from_db()
    second.refresh_from_db()
    assert first.status == S.ACCEPTED and second.status == S.DECLINED
    response = client.post(f"/en/requests/{first.pk}/answer/", {"decision": "accept", "next": "//evil.example"})
    assert response["Location"] == f"/en/requests/{first.pk}/"  # never an outside address


def test_handover_steps_and_rating_from_the_request_page(client, make_listing, recipient):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    respond(listing.donor, request.pk, accept=True)
    client.force_login(recipient)
    page = html(client.get(f"/en/requests/{request.pk}/"))
    assert "0771234567" in page and "Mark collected" in page and "Mark handed over" not in page
    client.post(f"/en/requests/{request.pk}/step/", {"status": "collected"})
    client.post(f"/en/requests/{request.pk}/step/", {"status": "completed"})
    request.refresh_from_db()
    assert request.status == S.COMPLETED
    page = html(client.get(f"/en/requests/{request.pk}/"))
    assert "Rate Dana Donor" in page
    client.post(f"/en/requests/{request.pk}/rate/", {"score": "5", "comment": "Kind"})
    assert Rating.objects.get().score == 5
    assert "Rate Dana Donor" not in html(client.get(f"/en/requests/{request.pk}/"))


def test_request_pages_are_private(client, make_listing, recipient, make_user):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    client.force_login(make_user(email="nosy@e2e.example.test"))
    assert client.get(f"/en/requests/{request.pk}/").status_code == 404
    client.post(f"/en/requests/{request.pk}/step/", {"status": "cancelled"})
    request.refresh_from_db()
    assert request.status == S.PENDING


def test_ended_requests_show_how_they_ended(client, make_listing, recipient):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    respond(listing.donor, request.pk, accept=True)
    change_status(listing.donor, request.pk, S.NO_SHOW)
    client.force_login(recipient)
    page = html(client.get(f"/en/requests/{request.pk}/"))
    assert "data-ended" in page and "No-show" in page
    assert "No-show" in html(client.get("/en/requests/?tab=closed"))
    assert "No-show" not in html(client.get("/en/requests/?tab=open"))


# ---------- recipients and NGOs ----------


def test_recipient_dashboard_lists_open_requests_and_ratings_to_give(client, make_listing, recipient):
    open_listing = make_listing(title="Bread")
    create_request(recipient, open_listing.pk, 1)
    done_listing = make_listing(title="Curry")
    done = create_request(recipient, done_listing.pk, 1)
    respond(done_listing.donor, done.pk, accept=True)
    change_status(done_listing.donor, done.pk, S.COMPLETED)
    client.force_login(recipient)
    page = html(client.get("/en/dashboard/"))
    assert "1 portions of Bread" in page and "Rate your handovers" in page and 'data-tour-target="find-button"' in page


def test_pending_ngo_sees_why_and_approved_ngo_runs_events(client, make_ngo, kandy, recipient):
    pending = make_ngo(email="wait@e2e.example.test", status=NgoProfile.Status.PENDING)
    client.force_login(pending)
    assert "waiting for admin approval" in html(client.get("/en/dashboard/"))
    assert client.get("/en/events/new/")["Location"] == "/en/dashboard/"

    ngo = make_ngo()
    client.force_login(ngo)
    start = future(48)
    response = client.post(
        "/en/events/new/",
        {
            "title": "Rice drive",
            "type": "food_drive",
            "starts_at": start,
            "district": kandy.pk,
            "location": "Town hall",
            "capacity": "20",
        },
    )
    event = CommunityEvent.objects.get(title="Rice drive")
    assert response["Location"] == f"/en/events/{event.pk}/"
    join_event(recipient, event.pk)
    assert "Ravi Recipient" in html(client.get(f"/en/events/{event.pk}/attendees/"))
    client.post(
        f"/en/events/{event.pk}/edit/",
        {
            "title": "Big rice drive",
            "type": "food_drive",
            "starts_at": start,
            "district": kandy.pk,
            "location": "Town hall",
            "capacity": "30",
        },
    )
    event.refresh_from_db()
    assert event.title == "Big rice drive" and event.capacity == 30
    client.post(f"/en/events/{event.pk}/cancel/")
    event.refresh_from_db()
    assert event.status == CommunityEvent.Status.CANCELLED
    assert "Your events" in html(client.get("/en/dashboard/"))


def test_others_cannot_manage_an_event(client, make_ngo, kandy):
    event = create_event(
        make_ngo(), EventInput("Drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1))
    )
    client.force_login(make_ngo(email="other@e2e.example.test", org_name="Other"))
    assert client.get(f"/en/events/{event.pk}/edit/").status_code == 404
    assert client.get(f"/en/events/{event.pk}/attendees/").status_code == 404


# ---------- notifications ----------


def test_notifications_page_bell_and_reading(client, recipient):
    notify(recipient, "ngo_approved")
    note = notify(recipient, "request_accepted", "/requests/", food="Rice", qty="2", unit="portions")
    client.force_login(recipient)
    page = html(client.get("/en/dashboard/"))
    assert 'class="bell__count">2<' in page
    listing = html(client.get("/en/notifications/"))
    assert "Your request was accepted" in listing and "2 portions of Rice is yours" in listing
    response = client.post(f"/en/notifications/{note.pk}/read/", {"next": "/en/requests/"})
    assert response["Location"] == "/en/requests/"
    assert 'class="bell__count">1<' in html(client.get("/en/notifications/bell/"))
    client.post("/en/notifications/read/")
    assert "bell__count" not in html(client.get("/en/notifications/bell/"))
    client.post(f"/en/notifications/{note.pk}/delete/")
    assert Notification.objects.filter(user=recipient).count() == 1


def test_notifications_show_in_the_readers_language(client, recipient):
    notify(recipient, "ngo_approved")
    client.force_login(recipient)
    assert "ඔබගේ සංවිධානය අනුමත කර ඇත" in html(client.get("/si/notifications/"))


# ---------- reports, feedback, settings ----------


def test_reporting_from_a_listing_page(client, make_listing, recipient):
    listing = make_listing()
    client.force_login(recipient)
    page = html(client.get(f"/en/food/{listing.pk}/"))
    assert 'name="target_type" value="listing"' in page
    response = client.post(
        "/en/report/",
        {"target_type": "listing", "target_id": listing.pk, "reason": "Smells off", "next": f"/en/food/{listing.pk}/"},
    )
    assert response["Location"] == f"/en/food/{listing.pk}/" and Report.objects.get().reason == "Smells off"


def test_reports_are_rate_limited_and_check_the_target(client, make_listing):
    listing = make_listing()
    for i in range(12):
        client.post("/en/report/", {"target_type": "listing", "target_id": listing.pk, "reason": f"Problem {i}"})
    assert Report.objects.count() == 10
    cache.clear()
    client.post("/en/report/", {"target_type": "listing", "target_id": "abc", "reason": "Broken"})
    assert Report.objects.count() == 10  # a malformed target is refused (and counts as an attempt)
    response = client.post(
        "/en/report/", {"target_type": "listing", "target_id": listing.pk, "reason": "x", "next": "//evil.example"}
    )
    assert response["Location"] == "/"


def test_feedback_and_the_admins_reply(client, recipient, admin_user):
    from apps.feedback.services import reply

    client.force_login(recipient)
    client.post("/en/feedback/", {"comment": "Lovely site", "rating": "5", "image": photo()})
    fb = Feedback.objects.get()
    assert fb.rating == 5 and fb.image.name.endswith(".webp")
    reply(admin_user, fb.pk, "Thank you!")
    assert "Thank you!" in html(client.get("/en/feedback/"))
    assert "Write your feedback." in html(client.post("/en/feedback/", {"comment": " "}))


def test_settings_profile_photo_and_alerts(client, recipient, kandy):
    from apps.geo.models import District

    galle = District.objects.get(name="Galle")
    client.force_login(recipient)
    assert client.get("/en/settings/").status_code == 200
    client.post(
        "/en/settings/",
        {
            "section": "profile",
            "p-name": "Ravi K",
            "p-phone": "0770001111",
            "p-district": galle.pk,
            "p-language": "ta",
            "p-avatar": jpeg_with_gps(),
        },
    )
    recipient.refresh_from_db()
    assert (recipient.name, recipient.phone, recipient.district, recipient.language) == (
        "Ravi K",
        "0770001111",
        galle,
        "ta",
    )
    with Image.open(recipient.avatar.path) as img:
        assert img.format == "WEBP" and max(img.size) <= 320 and not img.getexif()
    client.post(
        "/en/settings/",
        {
            "section": "alerts",
            "a-alert_districts": [kandy.pk, galle.pk],
            "a-alert_categories": ["bakery"],
            "a-alert_radius_km": "10",
            "a-alert_email": "on",
        },
    )
    recipient.refresh_from_db()
    assert set(recipient.alert_districts.all()) == {kandy, galle}
    assert recipient.alert_categories == ["bakery"] and recipient.alert_radius_km == 10 and recipient.alert_email
    client.post(
        "/en/settings/",
        {"section": "profile", "p-name": "Ravi K", "p-district": galle.pk, "p-language": "en", "p-remove_avatar": "on"},
    )
    recipient.refresh_from_db()
    assert not recipient.avatar


# ---------- admin dashboard and tours ----------


def test_admin_dashboard_shows_numbers_work_and_a_chart(client, admin_user, make_listing, make_ngo):
    from allauth.mfa.models import Authenticator

    Authenticator.objects.create(user=admin_user, type=Authenticator.Type.TOTP, data={"secret": "x"})
    make_listing()
    make_ngo(status=NgoProfile.Status.PENDING)
    client.force_login(admin_user)
    page = html(client.get("/en/admin/"))
    assert "Food on offer now" in page and "NGOs waiting for approval" in page and 'data-type="bar"' in page


@pytest.mark.parametrize("who", ["donor", "recipient", "ngo"])
def test_every_tour_step_points_at_something_on_the_dashboard(client, request, make_ngo, who, make_listing):
    user = make_ngo() if who == "ngo" else request.getfixturevalue(who)
    if who == "donor":
        make_listing()
    client.force_login(user)
    page = html(client.get("/en/dashboard/"))
    data = re.search(r'<script id="tour-steps" type="application/json">(.*?)</script>', page, re.S).group(1)
    import json

    tour = json.loads(data)
    assert tour["steps"]
    for step in tour["steps"]:
        assert f'data-tour-target="{step["target"]}"' in page, step["target"]
