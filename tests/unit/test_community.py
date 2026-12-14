"""Ratings, reports, NGO approval, events and feedback (v2 rules in docs/rules.md)."""

from datetime import timedelta
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.validators import validate_email
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.services import set_suspended
from apps.core.errors import Conflict, DomainError, NotAllowed, NotFound
from apps.core.models import AuditLog
from apps.events.models import CommunityEvent, EventSignup, EventSubscriber
from apps.events.selectors import happening_now, places_left, upcoming
from apps.events.services import (
    EventInput,
    cancel_event,
    create_event,
    delete_event,
    join_event,
    leave_event,
    subscribe,
    unsubscribe,
    update_event,
)
from apps.feedback.models import Feedback
from apps.feedback.services import reopen, reply, submit_feedback
from apps.organisations.models import NgoProfile
from apps.organisations.selectors import can_request_food, ngo_directory
from apps.organisations.services import approve_ngo, reject_ngo
from apps.ratings.selectors import rated_request_ids, summary_for
from apps.ratings.services import rate
from apps.reports.models import Report
from apps.reports.services import file_report, resolve_report
from apps.requests.models import FoodRequest
from apps.requests.services import change_status, create_request, respond
from tests.unit.conftest import photo

pytestmark = pytest.mark.django_db
S = FoodRequest.Status


@pytest.fixture
def completed(make_listing, recipient):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    respond(listing.donor, request.pk, accept=True)
    change_status(listing.donor, request.pk, S.COMPLETED)
    return request


# ---------- ratings ----------


def test_both_sides_rate_each_other_once(completed, recipient):
    donor = completed.listing.donor
    rate(recipient, completed.pk, 5, "Lovely food")
    rate(donor, completed.pk, 4)
    with pytest.raises(Conflict):
        rate(recipient, completed.pk, 3)
    assert summary_for(donor).average == 5.0 and summary_for(recipient).count == 1
    assert rated_request_ids(recipient, [completed.pk]) == {completed.pk}


def test_ratings_only_after_completion(make_listing, recipient):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    with pytest.raises(DomainError, match="completed"):
        rate(recipient, request.pk, 5)


@pytest.mark.parametrize("score", [0, 6])
def test_stars_are_one_to_five(completed, recipient, score):
    with pytest.raises(DomainError, match="1 to 5"):
        rate(recipient, completed.pk, score)


def test_outsiders_cannot_rate(completed, make_user):
    with pytest.raises(NotFound):
        rate(make_user(email="o@e2e.example.test"), completed.pk, 5)


def test_no_ratings_means_no_average(donor):
    assert summary_for(donor).average is None


# ---------- reports ----------


def test_anyone_can_report_even_signed_out(make_listing):
    from django.contrib.auth.models import AnonymousUser

    report, created = file_report(AnonymousUser(), "listing", make_listing().pk, "Looks unsafe")
    assert created and report.reporter is None and report.status == Report.Status.OPEN


def test_reporting_twice_while_open_adds_nothing(make_listing, recipient):
    listing = make_listing()
    first, _ = file_report(recipient, "listing", listing.pk, "Spoiled")
    again, created = file_report(recipient, "listing", listing.pk, "Still spoiled")
    assert not created and again.pk == first.pk


def test_report_rules(recipient):
    with pytest.raises(DomainError, match="yourself"):
        file_report(recipient, "user", recipient.pk, "That is me")
    with pytest.raises(NotFound):
        file_report(recipient, "event", 999_999, "Gone")
    with pytest.raises(DomainError, match="what you are reporting"):
        file_report(recipient, "planet", 1, "?")
    with pytest.raises(DomainError, match="what is wrong"):
        file_report(recipient, "user", recipient.pk, "")


def test_the_admin_resolves_reports_and_it_is_logged(make_listing, recipient, admin_user):
    report, _ = file_report(recipient, "listing", make_listing().pk, "Spam")
    with pytest.raises(NotAllowed):
        resolve_report(recipient, report.pk, Report.Status.DISMISSED)
    resolve_report(admin_user, report.pk, Report.Status.ACTIONED, "Closed it")
    report.refresh_from_db()
    assert report.status == Report.Status.ACTIONED and report.resolved_at
    assert AuditLog.objects.filter(action="report.actioned").exists()


# ---------- NGO approval and suspension ----------


def test_rejecting_an_ngo_needs_a_reason_the_ngo_sees(make_ngo, admin_user):
    ngo = make_ngo(status=NgoProfile.Status.PENDING)
    profile = ngo.ngo_profile
    with pytest.raises(DomainError, match="reason"):
        reject_ngo(admin_user, profile.pk, " ")
    reject_ngo(admin_user, profile.pk, "Registration number missing")
    profile.refresh_from_db()
    assert profile.status == NgoProfile.Status.REJECTED and profile.reject_reason == "Registration number missing"
    assert AuditLog.objects.filter(action="ngo.rejected", actor=admin_user).exists()
    assert not can_request_food(ngo)


def test_approving_an_ngo_lets_it_request_food_and_shows_it_in_the_directory(make_ngo, admin_user):
    ngo = make_ngo(status=NgoProfile.Status.PENDING)
    assert list(ngo_directory()) == []
    approve_ngo(admin_user, ngo.ngo_profile.pk)
    assert can_request_food(ngo) and [p.user for p in ngo_directory()] == [ngo]
    assert list(ngo_directory(district_id=ngo.district_id)) == [ngo.ngo_profile]


def test_only_the_admin_decides_on_ngos(make_ngo, recipient):
    with pytest.raises(NotAllowed):
        approve_ngo(recipient, make_ngo().ngo_profile.pk)


def test_suspending_blocks_and_restoring_unblocks(recipient, admin_user):
    set_suspended(admin_user, recipient.pk, True)
    recipient.refresh_from_db()
    assert recipient.is_suspended and not recipient.is_active and not can_request_food(recipient)
    set_suspended(admin_user, recipient.pk, False)
    recipient.refresh_from_db()
    assert can_request_food(recipient)
    assert AuditLog.objects.filter(action="user.suspend").exists()


def test_the_admin_account_cannot_be_suspended(admin_user, make_user, recipient):
    other_admin = make_user(email="a2@e2e.example.test", role=User.Role.ADMIN)
    with pytest.raises(NotAllowed, match="admin account"):
        set_suspended(admin_user, other_admin.pk, True)
    with pytest.raises(NotAllowed, match="Only the admin"):
        set_suspended(recipient, admin_user.pk, True)


# ---------- events ----------


def event_input(kandy, hours=24, **extra):
    start = timezone.now() + timedelta(hours=hours)
    return EventInput(
        title=extra.pop("title", "Rice drive"),
        type=extra.pop("type", "food_drive"),
        district=kandy,
        location="Kandy town hall",
        starts_at=extra.pop("starts_at", start),
        ends_at=extra.pop("ends_at", start + timedelta(hours=2)),
        capacity=extra.pop("capacity", 2),
        **extra,
    )


def test_approved_ngos_publish_events(make_ngo, kandy):
    event = create_event(make_ngo(), event_input(kandy))
    assert event.status == CommunityEvent.Status.PUBLISHED and list(upcoming()) == [event]


def test_pending_ngos_and_other_roles_cannot_publish(make_ngo, donor, kandy):
    with pytest.raises(NotAllowed, match="waiting for admin approval"):
        create_event(make_ngo(status=NgoProfile.Status.PENDING), event_input(kandy))
    with pytest.raises(NotAllowed, match="Only NGO accounts"):
        create_event(donor, event_input(kandy))


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        ({"hours": -1}, "start in the future"),
        ({"title": " "}, "title"),
        ({"type": "party"}, "event type"),
        ({"capacity": 0}, "at least 1"),
        ({"ends_at": timezone.now()}, "end after it starts"),
    ],
)
def test_event_rules(make_ngo, kandy, extra, message):
    with pytest.raises(DomainError, match=message):
        create_event(make_ngo(), event_input(kandy, **extra))


def test_joining_respects_capacity_and_is_idempotent(make_ngo, kandy, recipient, donor, make_user):
    event = create_event(make_ngo(), event_input(kandy, capacity=2))
    first = join_event(recipient, event.pk)
    assert join_event(recipient, event.pk).pk == first.pk
    join_event(donor, event.pk)
    assert places_left(event) == 0
    with pytest.raises(DomainError, match="full"):
        join_event(make_user(email="late@e2e.example.test"), event.pk)
    leave_event(donor, event.pk)
    assert places_left(event) == 1


def test_who_cannot_join(make_ngo, kandy, admin_user, recipient):
    ngo = make_ngo()
    event = create_event(ngo, event_input(kandy))
    with pytest.raises(NotAllowed):
        join_event(admin_user, event.pk)
    with pytest.raises(DomainError, match="organiser"):
        join_event(ngo, event.pk)
    cancel_event(ngo, event.pk)
    with pytest.raises(DomainError, match="cancelled"):
        join_event(recipient, event.pk)
    past = create_event(ngo, event_input(kandy))
    CommunityEvent.objects.filter(pk=past.pk).update(
        starts_at=timezone.now() - timedelta(hours=5), ends_at=timezone.now() - timedelta(hours=4)
    )
    with pytest.raises(DomainError, match="already taken place"):
        join_event(recipient, past.pk)
    with pytest.raises(NotFound):
        join_event(recipient, 999_999)


def test_capacity_cannot_drop_below_who_joined(make_ngo, kandy, recipient, donor):
    ngo = make_ngo()
    event = create_event(ngo, event_input(kandy, capacity=5))
    join_event(recipient, event.pk)
    join_event(donor, event.pk)
    with pytest.raises(DomainError, match="2 people have already joined"):
        update_event(ngo, event.pk, event_input(kandy, capacity=1, starts_at=event.starts_at, ends_at=event.ends_at))
    updated = update_event(
        ngo,
        event.pk,
        event_input(kandy, title="Bigger drive", capacity=3, starts_at=event.starts_at, ends_at=event.ends_at),
    )
    assert updated.title == "Bigger drive"


def test_only_the_organiser_edits_but_the_admin_can_cancel_and_delete(make_ngo, kandy, admin_user):
    ngo = make_ngo()
    other = make_ngo(email="other@e2e.example.test", org_name="Other")
    event = create_event(ngo, event_input(kandy))
    with pytest.raises(NotAllowed):
        update_event(other, event.pk, event_input(kandy))
    with pytest.raises(NotAllowed):
        update_event(admin_user, event.pk, event_input(kandy))
    cancel_event(admin_user, event.pk)
    assert AuditLog.objects.filter(action="event.cancel").exists()
    delete_event(admin_user, event.pk)
    assert not CommunityEvent.objects.exists()


def test_happening_now(make_ngo, kandy):
    ngo = make_ngo()
    now = timezone.now()
    running = create_event(ngo, event_input(kandy, title="Running"))
    CommunityEvent.objects.filter(pk=running.pk).update(
        starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1)
    )
    open_ended = create_event(ngo, event_input(kandy, title="Open ended", ends_at=None))
    CommunityEvent.objects.filter(pk=open_ended.pk).update(starts_at=now - timedelta(hours=1))
    create_event(ngo, event_input(kandy, title="Later"))
    assert {e.title for e in happening_now()} == {"Running", "Open ended"}


def test_anyone_can_subscribe_to_event_emails():
    subscribe("  Fan@Example.com ")
    subscribe("fan@example.com")
    assert list(EventSubscriber.objects.values_list("email", flat=True)) == ["fan@example.com"]
    with pytest.raises(DomainError):
        subscribe("not-an-email")
    unsubscribe("FAN@example.com")
    assert not EventSubscriber.objects.exists()


def test_signups_are_unique(make_ngo, kandy, recipient):
    event = create_event(make_ngo(), event_input(kandy))
    join_event(recipient, event.pk)
    assert EventSignup.objects.count() == 1


# ---------- feedback ----------


def test_members_send_feedback_and_the_admin_replies(recipient, admin_user):
    feedback = submit_feedback(recipient, "  The map is great ", rating=5)
    assert feedback.comment == "The map is great" and feedback.status == Feedback.Status.OPEN
    reply(admin_user, feedback.pk, "Thank you!")
    feedback.refresh_from_db()
    assert feedback.status == Feedback.Status.RESOLVED and feedback.replied_at
    reopen(admin_user, feedback.pk)
    feedback.refresh_from_db()
    assert feedback.status == Feedback.Status.OPEN and feedback.admin_reply == ""


def test_feedback_rules(recipient, admin_user):
    with pytest.raises(NotAllowed):
        submit_feedback(admin_user, "Hi")
    with pytest.raises(DomainError, match="Write"):
        submit_feedback(recipient, "  ")
    with pytest.raises(DomainError, match="3000"):
        submit_feedback(recipient, "x" * 3001)
    with pytest.raises(DomainError, match="1 to 5"):
        submit_feedback(recipient, "ok", rating=9)
    with pytest.raises(NotAllowed):
        reply(recipient, submit_feedback(recipient, "ok").pk, "self reply")
    with pytest.raises(DomainError, match="reply"):
        reply(admin_user, Feedback.objects.first().pk, " ")  # type: ignore[union-attr]


def test_feedback_about_a_handover_once_and_only_when_completed(completed, recipient, make_listing):
    submit_feedback(recipient, "Smooth handover", request_id=completed.pk)
    with pytest.raises(Conflict):
        submit_feedback(recipient, "Again", request_id=completed.pk)
    pending = create_request(recipient, make_listing().pk, 1)
    with pytest.raises(DomainError, match="completed handover"):
        submit_feedback(recipient, "Early", request_id=pending.pk)
    with pytest.raises(NotFound):
        submit_feedback(recipient, "Not mine", request_id=999_999)


def test_tour_targets_on_the_organisers_event_pages(client, make_ngo, kandy):
    """Only an approved NGO sees these pages, so the browser tour test cannot open them."""
    from apps.pages.tours import TOURS

    ngo = make_ngo()
    event = create_event(ngo, event_input(kandy))
    client.force_login(ngo)
    for path, name, target in (
        ("/en/events/new/", "create", ".form .panel"),
        (f"/en/events/{event.pk}/edit/", "edit", ".form .panel"),
        (f"/en/events/{event.pk}/attendees/", "attendees", "main h1"),
    ):
        assert [step[0] for step in TOURS[f"events:{name}"]] == [target]
        page = client.get(path).content.decode()
        if target == "main h1":
            assert "<h1" in page.split("<main", 1)[1]
        else:
            assert 'class="panel' in page.split('class="form', 1)[1].split("</form>", 1)[0]


# ---------- a rejected photo changes nothing ----------


def event_form(kandy, **extra):
    start = timezone.localtime(timezone.now() + timedelta(days=2))
    return {
        "title": "Rice drive",
        "type": "food_drive",
        "district": kandy.pk,
        "location": "Kandy town hall",
        "starts_at": start.strftime("%Y-%m-%dT%H:%M"),
        **extra,
    }


def not_a_photo() -> SimpleUploadedFile:
    return SimpleUploadedFile("broken.jpg", b"this is not a photo", content_type="image/jpeg")


def stored_files(settings) -> list:
    return [p for p in Path(settings.MEDIA_ROOT).rglob("*") if p.is_file()]


def test_a_rejected_photo_publishes_no_event(client, make_ngo, kandy, settings, django_capture_on_commit_callbacks):
    client.force_login(make_ngo())
    with django_capture_on_commit_callbacks() as announced:
        response = client.post("/en/events/new/", event_form(kandy, photos=[photo(), not_a_photo()]))
    assert response.status_code == 200 and "not a photo we can read" in response.content.decode()
    assert not CommunityEvent.objects.exists()
    assert announced == []
    assert stored_files(settings) == []


def test_a_rejected_photo_changes_no_event(client, make_ngo, kandy, settings):
    ngo = make_ngo()
    event = create_event(ngo, event_input(kandy))
    client.force_login(ngo)
    data = event_form(kandy, title="Changed", photos=[photo(), not_a_photo()])
    response = client.post(f"/en/events/{event.pk}/edit/", data)
    assert response.status_code == 200 and "not a photo we can read" in response.content.decode()
    event.refresh_from_db()
    assert event.title == "Rice drive" and not event.images.exists()
    assert stored_files(settings) == []


def test_good_photos_are_saved_with_a_new_event(client, make_ngo, kandy):
    client.force_login(make_ngo())
    response = client.post("/en/events/new/", event_form(kandy, photos=[photo(), photo("two.png")]))
    assert response.status_code == 302
    assert CommunityEvent.objects.get().images.count() == 2


def long_email() -> str:
    """300 characters that pass Django's validator but do not fit the 254-character column."""
    email = "a" * 64 + "@" + ".".join(["b" * 63] * 3) + "." + "c" * 40 + ".lk"
    validate_email(email)
    assert len(email) == 300
    return email


def test_a_too_long_email_is_refused_for_event_emails(client):
    response = client.post("/en/events/subscribe/", {"email": long_email()}, follow=True)
    assert "Enter a valid email address." in response.content.decode()
    assert not EventSubscriber.objects.exists()
