"""Audit phase 7c: odd input never gives a server error (A2-M1), the app's own rate limits count an IPv6 /64 (A2-L1), a
new line in an event title does not break the email subject (A2-L3), and the live connection copes (A2-L4)."""

import json
from datetime import timedelta

import pytest
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from apps.core.ratelimit import client_ip, mask_ip
from apps.core.safe_input import ascii_int, one_line
from apps.events.forms import EventForm
from apps.events.models import CommunityEvent
from apps.events.services import EventInput, create_event
from apps.notifications.models import PushSubscription
from apps.notifications.tasks import send_email
from apps.privacy.models import DataExport

NUL = "\x00"
SUPER = "²"  # a superscript two: isdigit() is true, int() fails

pytestmark = pytest.mark.django_db


def no_error(response) -> None:
    """The test client re-raises a crash, so reaching here already means no 500; a clean answer is 4xx or 3xx or 2xx."""
    assert response.status_code < 500


# ---------- A2-M1: one test per row ----------


@pytest.mark.parametrize(
    "path",
    [
        "/en/events/?district=%00",
        "/en/ngos/?district=%00",
        "/en/ngos/?q=a%00b",
        "/en/food/?near=%00",
        "/en/food/?near=kandy%00",
    ],
)
def test_nul_in_a_filter_is_a_clean_400(client, path):
    assert client.get(path).status_code == 400


def test_a_superscript_radius_is_ignored_not_a_crash(client, kandy):
    response = client.get("/en/food/?lat=7.29&lng=80.63&radius=" + SUPER)
    assert response.status_code == 200
    assert response.context["filters"].radius is None


def test_a_real_radius_still_works(client, kandy):
    response = client.get("/en/food/?lat=7.29&lng=80.63&radius=25")
    assert response.context["filters"].radius == 25


def test_nul_in_the_contact_form_is_refused(client):
    response = client.post(
        "/en/contact/", {"name": "A" + NUL, "email": "a@example.com", "message": "Hello there, long enough"}
    )
    assert response.status_code == 400


def test_nul_in_a_report_reason_is_refused(client):
    response = client.post("/en/report/", {"target_type": "listing", "target_id": "1", "reason": "bad" + NUL})
    assert response.status_code == 400


def test_nul_in_a_feedback_comment_is_refused(client, recipient):
    client.force_login(recipient)
    assert client.post("/en/feedback/", {"comment": "hi" + NUL, "rating": "5"}).status_code == 400


def test_nul_in_a_request_message_is_refused(client, recipient, make_listing):
    listing = make_listing()
    client.force_login(recipient)
    response = client.post(reverse("listings:request", args=[listing.pk]), {"quantity": "1", "message": "x" + NUL})
    assert response.status_code == 400


def test_nul_in_an_idempotency_key_is_refused(client, recipient, make_listing):
    listing = make_listing()
    client.force_login(recipient)
    response = client.post(
        reverse("listings:request", args=[listing.pk]), {"quantity": "1", "idempotency_key": "k" + NUL}
    )
    assert response.status_code == 400


@pytest.mark.parametrize("body", ["[]", '"x"', "5", "null", '{"endpoint": 5}', '{"endpoint": "a\\u0000b"}'])
def test_push_unsubscribe_takes_any_body(client, recipient, body):
    client.force_login(recipient)
    PushSubscription.objects.create(user=recipient, endpoint="https://fcm.googleapis.com/x", p256dh="p", auth="a")
    response = client.post("/en/notifications/push/unsubscribe/", body, content_type="application/json")
    assert response.status_code == 200
    assert PushSubscription.objects.filter(user=recipient).count() == 1  # nothing matched, nothing removed


def test_push_unsubscribe_still_removes_the_named_endpoint(client, recipient):
    client.force_login(recipient)
    PushSubscription.objects.create(user=recipient, endpoint="https://fcm.googleapis.com/x", p256dh="p", auth="a")
    body = json.dumps({"endpoint": "https://fcm.googleapis.com/x"})
    assert client.post("/en/notifications/push/unsubscribe/", body, content_type="application/json").status_code == 200
    assert not PushSubscription.objects.filter(user=recipient).exists()


def test_a_nul_in_the_export_token_is_a_404_or_400(client, recipient):
    client.force_login(recipient)
    assert DataExport.objects.count() == 0
    response = client.get("/en/settings/privacy/export/abc%00def/")
    assert response.status_code in (400, 404)


def test_a_long_event_email_is_a_form_error(make_ngo, kandy):
    form = EventForm(
        {
            "title": "Feast",
            "type": CommunityEvent.Type.FOOD_DRIVE,
            "starts_at": (timezone.localtime() + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M"),
            "district": kandy.pk,
            "location": "Hall",
            "contact_email": "a" * 300 + "@example.com",
        }
    )
    assert not form.is_valid()
    assert "contact_email" in form.errors


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
async def test_a_superscript_listing_does_not_crash_the_live_connection():
    communicator = await connect("/ws/live/?lang=en&listing=" + SUPER)
    communicator.scope["user"] = AnonymousUser()
    connected, _ = await communicator.connect()
    assert not connected  # nothing to listen to: closed cleanly, no crash


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
async def test_bytes_that_are_not_text_do_not_crash_the_live_connection():
    communicator = await connect("/ws/live/?lang=en&listing=%ff%fe")
    communicator.scope["user"] = AnonymousUser()
    connected, _ = await communicator.connect()
    assert not connected


# ---------- helpers ----------


def test_ascii_int_only_takes_plain_digits():
    assert ascii_int("25") == 25
    assert ascii_int(SUPER) is None and ascii_int("٣") is None and ascii_int("") is None and ascii_int("1" * 40) is None


def test_one_line_removes_line_breaks_and_controls():
    assert one_line("a\r\nb\x00c\u2028d") == "a b c d"


# ---------- A2-L1: IPv6 /64 ----------


def test_two_addresses_in_one_ipv6_network_share_a_key():
    assert mask_ip("2001:db8:1:2:aaaa::1") == mask_ip("2001:db8:1:2:bbbb:cccc::9") == "2001:db8:1:2::/64"
    assert mask_ip("2001:db8:1:3::1") != mask_ip("2001:db8:1:2::1")


def test_ipv4_and_odd_addresses_are_kept():
    assert mask_ip("203.0.113.9") == "203.0.113.9"
    assert mask_ip("::ffff:203.0.113.9") == "203.0.113.9"
    assert mask_ip("not an address") == "not an address"


def test_client_ip_masks_the_address(rf):
    request = rf.get("/", REMOTE_ADDR="2001:db8:1:2:dead:beef::1")
    assert client_ip(request) == "2001:db8:1:2::/64"


def test_the_contact_limit_follows_the_network_not_the_address(client, settings):
    from django.core.cache import cache

    cache.clear()
    data = {"name": "A", "email": "a@example.com", "message": "Hello there, long enough"}
    for n in range(5):
        client.post("/en/contact/", data, REMOTE_ADDR=f"2001:db8:9:9::{n + 1}")
    response = client.post("/en/contact/", data, REMOTE_ADDR="2001:db8:9:9:ffff::77")
    assert b"Too many attempts" in response.content


# ---------- A2-L3: a new line in an event title ----------


def event_form(title, kandy):
    return EventForm(
        {
            "title": title,
            "type": CommunityEvent.Type.FOOD_DRIVE,
            "starts_at": (timezone.localtime() + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M"),
            "district": kandy.pk,
            "location": "Hall\nRoad",
        }
    )


def test_a_new_line_in_an_event_title_is_replaced(kandy):
    form = event_form("Big\r\nFeast", kandy)
    assert form.is_valid(), form.errors
    assert form.cleaned_data["title"] == "Big Feast"
    assert form.cleaned_data["location"] == "Hall Road"


def test_an_old_title_with_a_new_line_still_sends_email(settings):
    send_email("someone@example.com", "Sharing Excess · Big\nFeast", "text")
    assert len(mail.outbox) == 1 and mail.outbox[0].subject == "Sharing Excess · Big Feast"


def test_the_event_email_to_subscribers_survives_a_stored_new_line(make_ngo, kandy):
    from apps.events.models import EventSubscriber
    from apps.notifications.tasks import email_event_subscribers

    ngo = make_ngo()
    event = create_event(
        ngo,
        EventInput(
            title="Feast",
            type=CommunityEvent.Type.FOOD_DRIVE,
            district=kandy,
            location="Hall",
            starts_at=timezone.now() + timedelta(days=3),
        ),
    )
    CommunityEvent.objects.filter(pk=event.pk).update(title="Big\nFeast")  # saved before this fix
    EventSubscriber.objects.create(email="sub@example.com", confirmed_at=timezone.now())
    mail.outbox.clear()
    email_event_subscribers(event.pk)
    assert [m.subject for m in mail.outbox] == ["Sharing Excess · Big Feast"]


# ---------- A2-L4: the live connection ----------


async def connect(path: str) -> WebsocketCommunicator:
    from config.asgi import application

    return WebsocketCommunicator(
        application, path, headers=[(b"origin", b"http://testserver"), (b"host", b"testserver")]
    )


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
async def test_a_guest_cannot_follow_a_closed_listing(make_listing):
    from apps.listings.models import Listing

    listing = await sync_to_async(make_listing)()
    await Listing.objects.filter(pk=listing.pk).aupdate(status=Listing.Status.CLOSED)
    communicator = await connect(f"/ws/live/?lang=en&listing={listing.pk}")
    communicator.scope["user"] = AnonymousUser()
    connected, _ = await communicator.connect()
    assert not connected


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
async def test_the_donor_can_still_follow_their_closed_listing(make_listing):
    from apps.listings.models import Listing

    listing = await sync_to_async(make_listing)()
    await Listing.objects.filter(pk=listing.pk).aupdate(status=Listing.Status.CLOSED)
    donor = await sync_to_async(lambda: listing.donor)()
    communicator = await connect(f"/ws/live/?lang=en&listing={listing.pk}")
    communicator.scope["user"] = donor
    connected, _ = await communicator.connect()
    assert connected
    await communicator.disconnect()


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
async def test_a_guest_cannot_follow_a_listing_that_does_not_exist():
    communicator = await connect("/ws/live/?lang=en&listing=99999999")
    communicator.scope["user"] = AnonymousUser()
    connected, _ = await communicator.connect()
    assert not connected
