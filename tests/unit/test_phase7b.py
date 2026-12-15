"""Audit phase 7b: erasure leaves no personal text behind (A2-H3), the data download is complete (A2-M5), and photo
files do not outlive their rows (A2-M4)."""

import json
import os
import time
from datetime import timedelta
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.utils import timezone

from apps.core.errors import DomainError
from apps.core.services import audit
from apps.events.models import EventImage
from apps.events.services import EventInput, add_images, cancel_event, confirm, create_event, join_event, subscribe
from apps.listings.models import ListingImage
from apps.listings.services import ListingInput, create_listing
from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.privacy import services
from apps.reports.services import file_report
from apps.requests.models import FoodRequest
from apps.requests.services import change_status, create_request, respond
from tests.unit.conftest import photo

pytestmark = pytest.mark.django_db
S = FoodRequest.Status


@pytest.fixture(autouse=True)
def _private_in_tmp(settings, tmp_path):
    settings.PRIVATE_ROOT = tmp_path / "private"


def media_files(settings) -> set[str]:
    root = Path(settings.MEDIA_ROOT)
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} if root.exists() else set()


# ---------- A2-H3: erasure ----------


def test_deleting_an_ngo_clears_the_text_of_its_public_events(make_ngo, kandy, client):
    ngo = make_ngo()
    when = timezone.now() + timedelta(days=1)
    event = create_event(
        ngo,
        EventInput(
            "Rice drive at Anna's house", "food_drive", kandy, "12 Temple Road", when, description="Call 0771234567"
        ),
    )
    cancel_event(ngo, event.pk)
    assert b"0771234567" in client.get(f"/en/events/{event.pk}/").content  # the probe: it is public before erasure

    services.erase_account(ngo)

    page = client.get(f"/en/events/{event.pk}/")
    assert page.status_code == 200  # the cancelled event stays listed, but without the person's words
    for text in (b"Rice drive", b"Temple Road", b"0771234567", b"Anna"):
        assert text not in page.content
    assert b">, Kandy" not in page.content  # no dangling comma where the place was
    event.refresh_from_db()
    assert (event.title, event.description, event.location) == (services.ERASED_EVENT, "", "")


def test_other_peoples_notifications_stop_naming_the_deleted_person(
    recipient, make_listing, make_user, donor, django_capture_on_commit_callbacks
):
    listing = make_listing(title="Bread")
    bystander = make_user(email="bystander@e2e.example.test", role="donor", name="Dora Donor")
    other = make_listing(owner=bystander, title="Bread")  # same food, same name asking: not the one being erased
    namesake = make_user(email="r2@e2e.example.test", name="Ravi Recipient")
    with django_capture_on_commit_callbacks(execute=True):
        create_request(recipient, listing.pk, 1)  # tells the donor: "Ravi Recipient requested your food"
        create_request(namesake, other.pk, 1)
    named = Notification.objects.filter(user=donor, kind="request_created")
    assert named.get().params["who"] == "Ravi Recipient"

    with django_capture_on_commit_callbacks(execute=True):
        services.erase_account(recipient)

    assert named.get().params["who"] == services.ERASED_NAME
    assert Notification.objects.get(user=bystander, kind="request_created").params["who"] == "Ravi Recipient"


def test_notifications_name_neither_the_ngo_nor_its_event(
    make_ngo, make_listing, recipient, kandy, django_capture_on_commit_callbacks
):
    ngo = make_ngo(org_name="Hope Kitchen")
    listing = make_listing(title="Rice")
    event = create_event(
        ngo, EventInput("Hope drive", "food_drive", kandy, "Hope Hall", timezone.now() + timedelta(days=1))
    )
    join_event(recipient, event.pk)
    with django_capture_on_commit_callbacks(execute=True):
        request = create_request(ngo, listing.pk, 1)
        respond(listing.donor, request.pk, accept=True)
        change_status(ngo, request.pk, S.CANCELLED)  # "Hope Kitchen cancelled the request"
        notify(recipient, "event_reminder", event="Hope drive", place="Hope Hall")
    assert "Hope" in json.dumps(Notification.objects.get(user=listing.donor, kind="request_cancelled").params)

    with django_capture_on_commit_callbacks(execute=True):
        services.erase_account(ngo)

    for note in Notification.objects.filter(user__in=[listing.donor, recipient]):
        assert "Hope" not in json.dumps(note.params)
    assert Notification.objects.get(user=recipient, kind="event_cancelled").params["event"] == services.ERASED_EVENT
    assert Notification.objects.get(user=recipient, kind="event_reminder").params["place"] == "-"


# ---------- A2-M5: the data download ----------


def test_the_download_includes_the_event_subscription_audit_entries_and_report_targets(
    recipient, make_listing, admin_user
):
    confirm(subscribe(recipient.email))
    listing = make_listing()
    file_report(recipient, "listing", listing.pk, "Looks old")
    audit(admin_user, "user.suspend", recipient)
    audit(admin_user, "user.suspend", admin_user)  # about someone else: not in this person's file

    data = services.collect(recipient)

    [sub] = data["event_email_subscription"]
    assert sub["email"] == recipient.email and sub["confirmed"]
    assert [(x["action"], x["by_me"]) for x in data["audit_entries"]] == [("user.suspend", False)]
    assert data["reports_made"][0]["record_number"] == listing.pk
    assert json.dumps(data)  # still plain JSON


def test_the_download_ignores_other_peoples_subscriptions(recipient):
    subscribe("someone-else@e2e.example.test")
    assert services.collect(recipient)["event_email_subscription"] == []


# ---------- A2-M4: photo files ----------


def bad_photo() -> SimpleUploadedFile:
    return SimpleUploadedFile("x.png", b"not an image", content_type="image/png")


def test_a_rejected_second_photo_leaves_no_files_behind(donor, kandy, settings):
    data = ListingInput(
        title="Rice",
        category="cooked_meals",
        unit="portions",
        quantity="5",
        district=kandy,
        area="Town",
        expires_at=timezone.now() + timedelta(hours=5),
        fulfilment="pickup",
        safety_confirmed=True,
    )
    before = media_files(settings)
    with pytest.raises(DomainError):
        create_listing(donor, data, [photo(), bad_photo()])
    assert media_files(settings) == before
    assert not ListingImage.objects.exists()


def test_deleting_a_photo_row_removes_its_files(make_listing, settings, django_capture_on_commit_callbacks):
    listing = make_listing()
    assert media_files(settings)  # photo and thumbnail
    with django_capture_on_commit_callbacks(execute=True):
        ListingImage.objects.filter(listing=listing).delete()  # what the admin inline does
    assert media_files(settings) == set()


def test_deleting_an_event_photo_row_removes_its_file(make_ngo, kandy, settings, django_capture_on_commit_callbacks):
    ngo = make_ngo()
    event = create_event(ngo, EventInput("Drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1)))
    add_images(ngo, event.pk, [photo()])
    assert len(media_files(settings)) == 1
    with django_capture_on_commit_callbacks(execute=True):
        EventImage.objects.get().delete()
    assert media_files(settings) == set()


def test_a_deleted_listing_takes_its_photos_with_it_by_cascade(
    make_listing, settings, django_capture_on_commit_callbacks
):
    listing = make_listing()
    with django_capture_on_commit_callbacks(execute=True):
        listing.delete()
    assert media_files(settings) == set()


def test_files_stay_when_the_delete_is_rolled_back(make_listing, settings):
    from django.db import transaction

    make_listing()
    before = media_files(settings)

    def delete_then_fail():
        with transaction.atomic():
            ListingImage.objects.all().delete()
            raise RuntimeError("roll back")

    with pytest.raises(RuntimeError):
        delete_then_fail()
    assert media_files(settings) == before and ListingImage.objects.exists()


def test_the_cleanup_command_lists_then_removes_old_orphans(make_listing, settings, capsys):
    make_listing()
    kept = media_files(settings)
    stray = Path(settings.MEDIA_ROOT) / "listings" / "2020" / "old.webp"
    stray.parent.mkdir(parents=True)
    stray.write_bytes(b"x")
    fresh = stray.with_name("new.webp")
    fresh.write_bytes(b"x")
    old = time.time() - 7200
    os.utime(stray, (old, old))

    call_command("clean_orphan_files")
    out = capsys.readouterr().out
    assert "listings/2020/old.webp" in out and "new.webp" not in out  # recent files could be mid-upload
    assert stray.exists()  # a plain run changes nothing

    call_command("clean_orphan_files", "--delete")
    assert not stray.exists() and fresh.exists()
    assert media_files(settings) == kept | {"listings/2020/new.webp"}
