"""The fixes from the dependency and bug check of 2026-12-22. Each test failed before its fix."""

import io
import json
from datetime import timedelta
from unittest import mock

import pytest
import requests
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from apps.accounts.models import User
from apps.accounts.moderation import suspend
from apps.core.errors import DomainError
from apps.core.images import to_webp
from apps.events.services import EventInput, cancel_event, create_event, delete_event, join_event, update_event
from apps.events.tasks import event_reminders
from apps.listings.services import delete_listing, update_listing
from apps.notifications.models import Notification, PushSubscription
from apps.notifications.tasks import send_push, weekly_digest
from apps.privacy.services import ERASED_NAME, erase_account
from apps.requests.models import FoodRequest
from apps.requests.services import change_status, create_request, respond
from apps.requests.tasks import answer_reminders, pickup_reminders
from tests.unit.test_community import event_input

pytestmark = pytest.mark.django_db


@pytest.fixture
def commit(django_capture_on_commit_callbacks):
    return lambda: django_capture_on_commit_callbacks(execute=True)


def told(user, kind):
    return Notification.objects.filter(user=user, kind=kind)


def as_input(event, **changes) -> EventInput:
    """What the edit form sends back: the event as it is, except for what the organiser typed over."""
    fields = ("title", "type", "district", "location", "starts_at", "ends_at", "capacity", "description")
    fields += ("contact_phone", "contact_email")
    return EventInput(**{name: getattr(event, name) for name in fields} | changes)


# ---------- 1: a deleted account's name leaves other people's notifications ----------


def _names_left(user, name="Ravi Recipient"):
    return [n.kind for n in Notification.objects.filter(user=user) if n.params.get("who") == name]


def test_erasing_forgets_the_name_after_a_title_change(make_listing, donor, recipient, commit):
    with commit():
        listing = make_listing()
        create_request(recipient, listing.pk, 1)
    with commit():
        update_listing(donor, listing.pk, title="Rice and two curries")
    with commit():
        erase_account(recipient)
    assert not _names_left(donor)


def test_erasing_forgets_a_name_that_was_changed_since(make_listing, donor, recipient, commit):
    with commit():
        create_request(recipient, make_listing().pk, 1)
    recipient.name = "Ravi R"
    recipient.save()
    with commit():
        erase_account(recipient)
    assert not _names_left(donor)


def test_erasing_forgets_the_name_in_the_waiting_reminder(make_listing, donor, recipient, commit):
    with commit():
        r = create_request(recipient, make_listing().pk, 1)
    FoodRequest.objects.filter(pk=r.pk).update(created_at=timezone.now() - timedelta(hours=3))
    with commit():
        assert answer_reminders() == 1
    with commit():
        erase_account(recipient)
    assert not _names_left(donor)


def test_erasing_forgets_the_name_in_rows_written_before_they_carried_the_request(
    make_listing, donor, recipient, commit
):
    with commit():
        listing = make_listing()
        r = create_request(recipient, listing.pk, 1)
    Notification.objects.filter(user=donor).delete()
    old = {"who": "Ravi Recipient", "food": "An older title", "qty": "1", "unit": "portions"}
    Notification.objects.create(user=donor, kind="request_created", params=old, link="/requests/")
    Notification.objects.create(user=donor, kind="answer_reminder", params=old, link=f"/requests/{r.pk}/")
    with commit():
        erase_account(recipient)
    assert not _names_left(donor)


def test_erasing_leaves_a_namesake_in_another_request_alone(make_listing, make_user, donor, recipient, commit):
    namesake = make_user(email="other@e2e.example.test", name="Ravi Recipient")
    with commit():
        listing = make_listing()
        create_request(recipient, listing.pk, 1)
        create_request(namesake, listing.pk, 1)
    with commit():
        erase_account(recipient)
    assert sorted(n.params["who"] for n in told(donor, "request_created")) == [ERASED_NAME, "Ravi Recipient"]


# ---------- 2: a suspended recipient holds no food ----------


def test_suspending_a_recipient_gives_their_waiting_food_back(make_listing, admin_user, donor, recipient, commit):
    with commit():
        listing = make_listing(quantity="5")
        r = create_request(recipient, listing.pk, 5)
    with commit():
        suspend(admin_user, recipient.pk, True)
    listing.refresh_from_db()
    assert FoodRequest.objects.get(pk=r.pk).status == "cancelled" and listing.quantity_available == 5
    assert told(donor, "request_cancelled").count() == 1 and not told(recipient, "request_cancelled")


def test_suspending_a_recipient_keeps_an_agreed_handover(make_listing, admin_user, donor, recipient, commit):
    with commit():
        r = create_request(recipient, make_listing().pk, 1)
        respond(donor, r.pk, accept=True)
    with commit():
        suspend(admin_user, recipient.pk, True)
    assert FoodRequest.objects.get(pk=r.pk).status == "accepted"


def test_a_donor_cannot_accept_someone_suspended_but_can_decline(make_listing, donor, recipient, commit):
    with commit():
        r = create_request(recipient, make_listing().pk, 1)
    User.objects.filter(pk=recipient.pk).update(is_suspended=True)
    with pytest.raises(DomainError):
        respond(donor, r.pk, accept=True)
    with commit():
        respond(donor, r.pk, accept=False, reason="No longer possible")
    assert FoodRequest.objects.get(pk=r.pk).status == "declined"


# ---------- 3 and 13: changing an event ----------


def test_people_who_joined_hear_of_a_new_time_and_are_reminded_again(make_ngo, recipient, kandy, commit):
    ngo = make_ngo()
    with commit():
        event = create_event(ngo, event_input(kandy, hours=0.5))
        signup = join_event(recipient, event.pk)
        assert event_reminders() == 1
    later = timezone.now() + timedelta(hours=48)
    with commit():
        update_event(ngo, event.pk, as_input(event, starts_at=later, ends_at=later + timedelta(hours=2)))
    signup.refresh_from_db()
    assert told(recipient, "event_changed").count() == 1
    assert signup.reminded_hour_at is None and signup.reminded_start_at is None


def test_people_who_joined_hear_of_a_new_place(make_ngo, recipient, kandy, commit):
    ngo = make_ngo()
    with commit():
        event = create_event(ngo, event_input(kandy))
        join_event(recipient, event.pk)
    with commit():
        update_event(ngo, event.pk, as_input(event, location="Peradeniya gardens"))
    assert told(recipient, "event_changed").count() == 1


def test_a_new_title_or_a_cancelled_event_sends_nothing(make_ngo, recipient, kandy, commit):
    ngo = make_ngo()
    with commit():
        event = create_event(ngo, event_input(kandy))
        join_event(recipient, event.pk)
    with commit():
        update_event(ngo, event.pk, as_input(event, title="Rice and dhal drive"))
    with commit():
        cancel_event(ngo, event.pk)
    event.refresh_from_db()
    with commit():
        update_event(ngo, event.pk, as_input(event, location="Somewhere else"))
    assert not told(recipient, "event_changed")


def test_a_finished_event_keeps_its_date_but_its_words_can_be_corrected(make_ngo, kandy):
    ngo = make_ngo()
    event = create_event(ngo, event_input(kandy))
    event.starts_at = timezone.now() - timedelta(days=9)
    event.ends_at = event.starts_at + timedelta(hours=1)
    event.save()
    later = timezone.now() + timedelta(hours=48)
    with pytest.raises(DomainError):
        update_event(ngo, event.pk, as_input(event, starts_at=later, ends_at=later + timedelta(hours=2)))
    with pytest.raises(DomainError):
        update_event(ngo, event.pk, as_input(event, ends_at=later))
    assert update_event(ngo, event.pk, as_input(event, description="Thank you all")).description == "Thank you all"


@pytest.mark.parametrize(("started", "open_to_change"), [(timedelta(minutes=10), True), (timedelta(hours=4), False)])
def test_an_event_without_an_end_time_runs_for_a_while(make_ngo, recipient, kandy, commit, started, open_to_change):
    ngo = make_ngo()
    with commit():
        event = create_event(ngo, event_input(kandy, ends_at=None))
        join_event(recipient, event.pk)
    event.starts_at = timezone.now() - started
    event.save()
    changed = as_input(event, starts_at=timezone.now() + timedelta(hours=48))
    if open_to_change:
        with commit():
            update_event(ngo, event.pk, changed)
        assert told(recipient, "event_changed").count() == 1
    else:
        with pytest.raises(DomainError):
            update_event(ngo, event.pk, changed)


# ---------- 4: changing where or until when food can be collected ----------


@pytest.fixture
def accepted(make_listing, donor, recipient, commit):
    with commit():
        listing = make_listing(hours=0.5)
        r = create_request(recipient, listing.pk, 1)
        respond(donor, r.pk, accept=True)
    listing.refresh_from_db()
    return listing, r


@pytest.mark.parametrize("change", ["pickup_address", "expires_at"])
def test_an_accepted_recipient_hears_of_new_pickup_details(accepted, donor, recipient, commit, change):
    listing, r = accepted
    value = "99 New Road" if change == "pickup_address" else timezone.now() + timedelta(hours=5)
    with commit():
        update_listing(donor, listing.pk, **{change: value})
    note = told(recipient, "pickup_changed").get()
    assert note.link == f"/requests/{r.pk}/" and "99 New Road" not in json.dumps(note.params)


def test_a_later_expiry_brings_a_second_pickup_reminder(accepted, donor, commit):
    listing, _request = accepted
    with commit():
        assert pickup_reminders() == 1
    with commit():
        update_listing(donor, listing.pk, expires_at=timezone.now() + timedelta(minutes=50))
    with commit():
        assert pickup_reminders() == 1


def test_saving_the_form_without_a_new_address_or_time_sends_nothing(accepted, donor, recipient, commit):
    listing, _request = accepted
    with commit():
        update_listing(
            donor,
            listing.pk,
            title="Rice and two curries",
            pickup_address=listing.pickup_address,
            expires_at=listing.expires_at.replace(second=0, microsecond=0),
        )
    assert not told(recipient, "pickup_changed")


# ---------- 8 to 11: uploads, push and the weekly email ----------


def _picture(fmt: str, **options) -> SimpleUploadedFile:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8)).save(buf, fmt, **options)
    return SimpleUploadedFile("x.png", buf.getvalue())


@pytest.mark.parametrize("fmt", ["TIFF", "BMP", "PPM", "GIF"])
def test_uploads_accept_only_the_promised_formats(fmt):
    with pytest.raises(DomainError):
        to_webp(_picture(fmt), 100)


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
def test_uploads_still_accept_the_promised_formats(fmt):
    assert to_webp(_picture(fmt), 100).name.endswith(".webp")


def test_uploads_still_accept_a_phones_multi_picture_jpeg():
    second = Image.new("RGB", (8, 8), (200, 0, 0))
    assert to_webp(_picture("MPO", save_all=True, append_images=[second]), 100).name.endswith(".webp")


@pytest.mark.parametrize("key", ["p256dh", "auth"])
def test_push_keys_with_a_nul_byte_are_refused(client, recipient, key):
    client.force_login(recipient)
    keys = {"p256dh": "a", "auth": "b"} | {key: "a\x00"}
    body = json.dumps({"endpoint": "https://fcm.googleapis.com/fcm/send/1", "keys": keys})
    response = client.post("/en/notifications/push/subscribe/", body, content_type="application/json")
    assert response.status_code == 400 and not PushSubscription.objects.exists()


@pytest.mark.parametrize("error", [requests.ConnectionError("down"), ValueError("bad key")])
def test_one_broken_browser_does_not_stop_the_others(recipient, settings, error):
    settings.VAPID_PRIVATE_KEY = "x"
    for i in range(2):
        PushSubscription.objects.create(
            user=recipient, endpoint=f"https://fcm.googleapis.com/fcm/send/{i}", p256dh="a", auth="b"
        )
    note = Notification.objects.create(user=recipient, kind="export_ready", params={})
    with mock.patch("pywebpush.webpush", autospec=True, side_effect=error) as push:
        send_push(note.pk)
    assert push.call_count == 2 and push.call_args.kwargs["timeout"] == 10


def test_the_weekly_email_counts_handovers_in_any_unit(make_listing, donor, recipient, commit, mailoutbox):
    with commit():
        for unit in ("loaves", "packs"):
            r = create_request(recipient, make_listing(unit=unit, quantity="4").pk, "0.5")
            respond(donor, r.pk, accept=True)
            change_status(donor, r.pk, "completed")
    mailoutbox.clear()
    with commit():
        assert weekly_digest() == 1
    mail = mailoutbox[-1]
    assert "Handovers completed last week: 2" in mail.body and "0 meals" not in mail.body + mail.subject
    assert mail.subject.endswith("Handovers completed: 2")


# ---------- 12: the donor's words go with their account ----------


def test_erasing_a_donor_removes_the_reason_they_typed(make_listing, donor, recipient, commit):
    with commit():
        r = create_request(recipient, make_listing().pk, 1)
        respond(donor, r.pk, accept=False, reason="Call me on 0770000000")
    with commit():
        erase_account(donor)
    assert FoodRequest.objects.get(pk=r.pk).decline_reason == ""
    assert "0770000000" not in json.dumps([n.params for n in told(recipient, "request_declined")])


def test_erasing_a_donor_keeps_the_same_words_typed_by_another(make_listing, make_user, donor, recipient, commit):
    other = make_user(email="baker@e2e.example.test", role=User.Role.DONOR, name="Bala Baker")
    with commit():
        for owner in (donor, other):
            r = create_request(recipient, make_listing(owner=owner).pk, 1)
            respond(owner, r.pk, accept=False, reason="Already given away")
    with commit():
        erase_account(donor)
    assert sorted(n.params["reason"] for n in told(recipient, "request_declined")) == ["", "Already given away"]


def test_erasing_a_donor_still_says_why_their_open_requests_ended(make_listing, donor, recipient, commit):
    with commit():
        r = create_request(recipient, make_listing().pk, 1)
    with commit():
        erase_account(donor)
    assert FoodRequest.objects.get(pk=r.pk).decline_reason == "The other person deleted their account."


# ---------- 15: the admin deletes something people are waiting for ----------


def test_deleting_a_listing_tells_those_who_asked(make_listing, admin_user, recipient, commit):
    with commit():
        listing = make_listing()
        create_request(recipient, listing.pk, 1)
    with commit():
        delete_listing(admin_user, listing.pk)
    assert told(recipient, "food_removed").get().params == {"food": "Rice and curry"}


def test_deleting_an_event_tells_those_who_joined(make_ngo, admin_user, recipient, kandy, commit):
    with commit():
        event = create_event(make_ngo(), event_input(kandy))
        join_event(recipient, event.pk)
    with commit():
        delete_event(admin_user, event.pk)
    assert told(recipient, "event_cancelled").get().params == {"event": "Rice drive"}


def test_deleting_an_event_already_cancelled_tells_nobody_twice(make_ngo, admin_user, recipient, kandy, commit):
    ngo = make_ngo()
    with commit():
        event = create_event(ngo, event_input(kandy))
        join_event(recipient, event.pk)
        cancel_event(ngo, event.pk)
    with commit():
        delete_event(admin_user, event.pk)
    assert told(recipient, "event_cancelled").count() == 1
