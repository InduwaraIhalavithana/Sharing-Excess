"""Audit phase 5: confirming actions that cannot be undone (M5), the 403 page (L1), the phone tab bar's "+" (L2),
singular units (L3) and admin field labels (L11). The phone layout itself (M6) is in the browser tests."""

import re
from datetime import timedelta
from html.parser import HTMLParser

import pytest
from django.utils import timezone, translation

from apps.events.models import CommunityEvent
from apps.events.services import EventInput, create_event
from apps.listings.models import Listing, Unit
from apps.notifications.kinds import render
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.requests.models import FoodRequest
from apps.requests.services import create_request, respond

pytestmark = pytest.mark.django_db
S = FoodRequest.Status
YES = {"confirm": "yes"}
NOT_CONFIRMED = "Nothing was changed. Confirm the action first."


def html(response) -> str:
    return response.content.decode()


def confirm_boxes(page: str) -> list[str]:
    return re.findall(r'<details class="confirm">.*?</details>', page, re.S)


# ---------- M5: nothing that cannot be undone happens on one click ----------


def test_closing_a_listing_needs_the_confirmation(client, make_listing):
    listing = make_listing()
    client.force_login(listing.donor)
    assert len(confirm_boxes(html(client.get(f"/en/food/{listing.pk}/edit/")))) == 1
    response = client.post(f"/en/food/{listing.pk}/close/", follow=True)
    listing.refresh_from_db()
    assert listing.status == Listing.Status.ACTIVE and NOT_CONFIRMED in html(response)
    client.post(f"/en/food/{listing.pk}/close/", YES)
    listing.refresh_from_db()
    assert listing.status == Listing.Status.CLOSED


def test_cancelling_an_event_needs_the_confirmation(client, make_ngo, kandy):
    ngo = make_ngo()
    event = create_event(ngo, EventInput("Drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1)))
    client.force_login(ngo)
    assert len(confirm_boxes(html(client.get(f"/en/events/{event.pk}/edit/")))) == 1
    response = client.post(f"/en/events/{event.pk}/cancel/", follow=True)
    event.refresh_from_db()
    assert event.status == CommunityEvent.Status.PUBLISHED and NOT_CONFIRMED in html(response)
    client.post(f"/en/events/{event.pk}/cancel/", YES)
    event.refresh_from_db()
    assert event.status == CommunityEvent.Status.CANCELLED


@pytest.mark.parametrize("htmx", [False, True])
def test_cancelling_from_the_listing_needs_the_confirmation(client, make_listing, recipient, htmx):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    client.force_login(recipient)
    headers = {"HTTP_HX_REQUEST": "true"} if htmx else {}
    url = f"/en/food/{listing.pk}/requests/{request.pk}/cancel/"
    response = client.post(url, follow=not htmx, **headers)
    request.refresh_from_db()
    assert request.status == S.PENDING and NOT_CONFIRMED in html(response)
    client.post(url, YES, **headers)
    request.refresh_from_db()
    assert request.status == S.CANCELLED


@pytest.mark.parametrize(("who", "target"), [("donor", "no_show"), ("recipient", "cancelled")])
def test_ending_a_request_needs_the_confirmation(client, make_listing, recipient, who, target):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    respond(listing.donor, request.pk, accept=True)
    client.force_login(listing.donor if who == "donor" else recipient)
    assert confirm_boxes(html(client.get(f"/en/requests/{request.pk}/")))
    response = client.post(f"/en/requests/{request.pk}/step/", {"status": target}, follow=True)
    request.refresh_from_db()
    assert request.status == S.ACCEPTED and NOT_CONFIRMED in html(response)
    client.post(f"/en/requests/{request.pk}/step/", {"status": target, **YES})
    request.refresh_from_db()
    assert request.status == target


def test_deleting_a_notification_needs_the_confirmation(client, recipient):
    notify(recipient, "ngo_approved")
    note = Notification.objects.get(user=recipient)
    client.force_login(recipient)
    assert len(confirm_boxes(html(client.get("/en/notifications/")))) == 1
    response = client.post(f"/en/notifications/{note.pk}/delete/", follow=True)
    assert Notification.objects.filter(pk=note.pk).exists() and NOT_CONFIRMED in html(response)
    client.post(f"/en/notifications/{note.pk}/delete/", YES)
    assert not Notification.objects.filter(pk=note.pk).exists()


# ---------- L1: a page for "not for your account" ----------


@pytest.mark.parametrize(
    ("lang", "heading"),
    [
        ("en", "This page isn't for your account"),
        ("si", "මෙම පිටුව ඔබගේ ගිණුම සඳහා නොවේ"),
        ("ta", "இந்தப் பக்கம் உங்கள் கணக்கிற்கு அல்ல"),
    ],
)
def test_forbidden_pages_look_like_the_site(client, recipient, lang, heading):
    client.force_login(recipient)
    response = client.get(f"/{lang}/food/new/")
    assert response.status_code == 403
    page = html(response)
    assert heading in page and f'href="/{lang}/dashboard/"' in page and f'<html lang="{lang}"' in page


# ---------- L2: the "+" says where it goes ----------


def plus_link(page: str) -> tuple[str, str]:
    bar = re.search(r'<nav class="tabbar".*?</nav>', page, re.S)
    assert bar
    match = re.search(r'<a href="([^"]+)" aria-label="([^"]+)"><span class="tabbar__plus">', bar.group())
    assert match
    return match.group(1), match.group(2)


def test_the_plus_button_is_named_after_where_it_goes(client, donor, recipient, make_ngo):
    assert plus_link(html(client.get("/en/"))) == ("/en/accounts/signup/", "Create an account")
    for user, expected in [
        (donor, ("/en/food/new/", "Share food")),
        (recipient, ("/en/food/", "Find food")),
        (make_ngo(), ("/en/food/", "Find food")),
    ]:
        client.force_login(user)
        assert plus_link(html(client.get("/en/"))) == expected


# ---------- L3: one pack, not one packs ----------

SINGULAR = {
    "packs": ("pack", "ඇසුරුම්", "பொதி"),
    "packets": ("packet", "පැකට්", "பாக்கெட்"),
    "portions": ("portion", "කොටස්", "பங்கு"),
    "pieces": ("piece", "කෑලි", "துண்டு"),
    "boxes": ("box", "පෙට්ටි", "பெட்டி"),
    "loaves": ("loaf", "පාන් ගෙඩි", "ரொட்டி"),
    "meals": ("meal", "ආහාර වේල්", "உணவு"),
    "sets": ("set", "කට්ටල", "தொகுப்பு"),
    "bags": ("bag", "බෑග්", "பை"),
}


@pytest.mark.parametrize("unit", list(SINGULAR))
def test_every_counted_unit_has_a_singular_in_each_language(unit):
    for lang, word in zip(["en", "si", "ta"], SINGULAR[unit], strict=True):
        with translation.override(lang):
            listing = Listing(unit=unit, quantity_available=1, quantity_total=3)
            assert listing.unit_left == word
            assert FoodRequest(listing=listing, quantity=1).unit_label == word
            assert listing.unit_held == str(Unit(unit).label)  # two are held: plural


def test_weights_and_volumes_do_not_change():
    for unit in ["kg", "g", "l", "ml"]:
        assert Listing(unit=unit, quantity_available=1, quantity_total=1).unit_left == unit


def test_one_is_singular_on_the_pages_and_in_notifications(client, make_listing, recipient):
    listing = make_listing(unit="packs", quantity="1", title="Red rice")
    page = html(client.get(f"/en/food/{listing.pk}/"))
    assert "1 pack left" in re.sub(r"<[^>]+>|\s+", " ", page).replace("  ", " ") and "1 packs" not in page
    create_request(recipient, listing.pk, 1)
    client.force_login(recipient)
    assert "1 pack of Red rice" in html(client.get("/en/requests/"))
    assert render("request_accepted", {"food": "Rice", "qty": "1", "unit": "packs"}).body.startswith("1 pack of ")
    assert render("request_accepted", {"food": "Rice", "qty": "1.5", "unit": "packs"}).body.startswith("1.5 packs of ")


def test_only_one_left_reads_right_in_the_error(make_listing, recipient):
    from apps.core.errors import DomainError

    listing = make_listing(unit="loaves", quantity="1")
    with pytest.raises(DomainError, match=r"Only 1 loaf left"):
        create_request(recipient, listing.pk, 2)


# ---------- L11: admin fields that a screen reader can name ----------


class Fields(HTMLParser):
    """Visible form fields with no label, no aria-label and no aria-labelledby."""

    def __init__(self, page: str):
        super().__init__()
        self.labelled: set[str] = set()
        self.fields: list[dict] = []
        self.inside = 0
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "label":
            self.inside += 1
            if a.get("for"):
                self.labelled.add(a["for"])
        if tag in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit", "button"):
            self.fields.append({**a, "wrapped": self.inside > 0})

    def handle_endtag(self, tag):
        if tag == "label":
            self.inside -= 1

    def unnamed(self) -> list[str]:
        return [
            a.get("name", "?")
            for a in self.fields
            if not (a["wrapped"] or a.get("id") in self.labelled or a.get("aria-label") or a.get("aria-labelledby"))
        ]


def test_admin_search_and_date_fields_have_names(client, admin_user, make_listing, make_ngo, kandy):
    listing = make_listing()
    event = create_event(
        make_ngo(), EventInput("Drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1))
    )
    client.force_login(admin_user)
    for url in [
        "/en/admin/listings/listing/",
        f"/en/admin/listings/listing/{listing.pk}/change/",
        "/en/admin/events/communityevent/",
        f"/en/admin/events/communityevent/{event.pk}/change/",
    ]:
        response = client.get(url)
        assert response.status_code == 200
        assert Fields(html(response)).unnamed() == [], url
