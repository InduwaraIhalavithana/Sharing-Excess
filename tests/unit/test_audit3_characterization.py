"""Audit 3, phase 3: pins what the data download holds and what an erased account leaves behind, so that splitting
`privacy.services.collect` and `erase_account` into smaller functions cannot change either one unnoticed."""

import json
import os
import re
from datetime import timedelta
from pathlib import Path

import pytest
from allauth.account.models import EmailAddress
from django.core.cache import cache
from django.utils import timezone

from apps.accounts.models import User
from apps.events.models import CommunityEvent, EventImage, EventSignup, EventSubscriber
from apps.events.services import EventInput, add_images, confirm, create_event, join_event, subscribe
from apps.feedback.models import Feedback
from apps.feedback.services import submit_feedback
from apps.listings.models import Listing, ListingImage
from apps.notifications.models import Notification, PushSubscription
from apps.notifications.services import notify
from apps.organisations.models import NgoProfile
from apps.privacy import services
from apps.privacy.models import Consent, DataExport
from apps.ratings.models import Rating
from apps.ratings.services import rate
from apps.reports.models import Report
from apps.reports.services import file_report
from apps.requests.models import FoodRequest
from apps.requests.services import change_status, create_request, respond
from tests.unit.conftest import photo

pytestmark = pytest.mark.django_db
SNAPSHOTS = Path(__file__).parent / "snapshots"
S = FoodRequest.Status


@pytest.fixture(autouse=True)
def _private_in_tmp(settings, tmp_path):
    settings.PRIVATE_ROOT = tmp_path / "private"
    cache.clear()


def _plain(value):
    """Times and record numbers differ from run to run; everything else must not."""
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    text = re.sub(r"\d{4}-\d\d-\d\dT[\d:.]+(\+\d\d:\d\d)?", "<time>", text)
    text = re.sub(r'"record_number": "?\d+"?', '"record_number": "<n>"', text)
    text = re.sub(r'("request_id"[:,] )\d+', r'\1"<n>"', text)
    return json.loads(text)


@pytest.fixture
def world(recipient, make_listing, make_ngo, make_user, kandy, admin_user, django_capture_on_commit_callbacks):
    """One recipient who has done a little of everything, and one NGO that organises an event."""
    with django_capture_on_commit_callbacks(execute=True):
        ngo = make_ngo(org_name="Hope Kitchen")
        when = timezone.now() + timedelta(days=1)
        wanted = make_listing(title="Rice", quantity="10", area="Peradeniya")
        pending = create_request(recipient, wanted.pk, 2, message="Private message")
        bread = make_listing(title="Bread")
        done = create_request(recipient, bread.pk, 1)
        respond(bread.donor, done.pk, accept=True)
        change_status(bread.donor, done.pk, S.COMPLETED)
        rate(recipient, done.pk, 5, "Lovely people")
        rate(bread.donor, done.pk, 4, "Polite")
        file_report(recipient, "listing", wanted.pk, "Looks old")
        submit_feedback(recipient, "My private feedback")
        event = create_event(ngo, EventInput("Drive", "food_drive", kandy, "Hall", when, contact_phone="0771234567"))
        add_images(ngo, event.pk, [photo()])
        join_event(recipient, event.pk)
        fan = make_user(email="fan@e2e.example.test", name="Fiona Fan")
        join_event(fan, event.pk)
        notify(fan, "event_reminder", event="Drive", place="Hall")
        confirm(subscribe(recipient.email))
        EmailAddress.objects.create(user=recipient, email="second@e2e.example.test", verified=True)
        subscribe("second@e2e.example.test")
        subscribe("other@e2e.example.test")
        notify(recipient, "ngo_approved")
        PushSubscription.objects.create(
            user=recipient, endpoint="https://fcm.googleapis.com/fcm/send/x", p256dh="k", auth="a"
        )
        services.set_consent(recipient, "push", True)
        recipient.phone = "0771234567"
        recipient.save()
        services.build(DataExport.objects.create(user=recipient))
    return {"recipient": recipient, "ngo": ngo, "pending": pending, "wanted": wanted, "event": event}


def _left_behind() -> dict:
    """What is in the database for the people involved, with the fields that carry words or contact details."""
    return _plain(
        {
            "users": sorted(
                (u.name, u.email.split("@")[1], u.phone, bool(u.avatar), u.district_id is None, u.is_active)
                for u in User.objects.filter(is_staff=False, is_superuser=False)
            ),
            "listings": sorted(
                (x.title, x.status, x.pickup_address, x.contact_phone, x.description) for x in Listing.objects.all()
            ),
            "listing_images": ListingImage.objects.count(),
            "requests": sorted((r.listing.title, r.status, r.message) for r in FoodRequest.objects.all()),
            "ratings": sorted((x.score, x.comment) for x in Rating.objects.all()),
            "reports": sorted((r.reason, r.reporter_id is None) for r in Report.objects.all()),
            "feedback": Feedback.objects.count(),
            "events": sorted(
                (e.title, e.status, e.description, e.location, e.contact_phone, e.contact_email, e.point is None)
                for e in CommunityEvent.objects.all()
            ),
            "event_images": EventImage.objects.count(),
            "signups": EventSignup.objects.count(),
            "subscribers": sorted(EventSubscriber.objects.values_list("email", flat=True)),
            "ngo": sorted((n.org_name, n.description, n.status) for n in NgoProfile.objects.all()),
            "notifications": sorted((n.kind, sorted(n.params.items())) for n in Notification.objects.all()),
            "push": PushSubscription.objects.count(),
            "consents": Consent.objects.count(),
            "exports": DataExport.objects.count(),
            "emails": sorted(EmailAddress.objects.values_list("email", flat=True)),
        }
    )


def _matches_snapshot(name: str, value) -> None:
    """Compare with tests/unit/snapshots/<name>.json. To accept a change on purpose: UPDATE_SNAPSHOTS=1 pytest ..."""
    path = SNAPSHOTS / f"{name}.json"
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=1) + "\n"
    if os.environ.get("UPDATE_SNAPSHOTS"):
        SNAPSHOTS.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    assert path.read_text(encoding="utf-8") == text


def test_the_download_of_a_busy_recipient_and_of_an_ngo(world):
    _matches_snapshot("collect_recipient", _plain(services.collect(world["recipient"])))
    _matches_snapshot("collect_ngo", _plain(services.collect(world["ngo"])))


def test_what_an_erased_recipient_and_ngo_leave_behind(world, django_capture_on_commit_callbacks):
    _matches_snapshot("left_before_erasure", _left_behind())
    with django_capture_on_commit_callbacks(execute=True):
        services.erase_account(world["recipient"])
    _matches_snapshot("left_after_recipient", _left_behind())
    with django_capture_on_commit_callbacks(execute=True):
        services.erase_account(world["ngo"])
    _matches_snapshot("left_after_ngo", _left_behind())
