"""Phase 6: PDPA rights (consent, export, erasure, retention) and security (access control, rate limits,
headers, uploads)."""

import json
from datetime import timedelta
from pathlib import Path
from unittest import mock

import pytest
from allauth.account.models import EmailAddress
from django.core.cache import cache
from django.utils import timezone

from apps.accounts.models import User
from apps.core.models import AuditLog
from apps.events.models import CommunityEvent, EventImage, EventSubscriber
from apps.events.services import (
    EventInput,
    add_images,
    cancel_event,
    confirm,
    create_event,
    join_event,
    subscribe,
)
from apps.feedback.services import submit_feedback
from apps.listings.models import Listing, ListingImage
from apps.notifications.models import Notification, PushSubscription
from apps.notifications.services import notify
from apps.notifications.tasks import send_push
from apps.pages.models import ContactMessage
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
S = FoodRequest.Status


@pytest.fixture(autouse=True)
def _private_in_tmp(settings, tmp_path):
    settings.PRIVATE_ROOT = tmp_path / "private"
    cache.clear()


def reauthed(client, user):
    """Sign in as if the person just entered their password (export and deletion ask for that)."""
    client.force_login(user)
    session = client.session
    session["account_authentication_methods_user"] = str(user.pk)
    session["account_authentication_methods"] = [
        {"method": "password", "at": timezone.now().timestamp(), "reauthenticated": True}
    ]
    session.save()
    return client


# ---------- consent ----------


def test_consents_are_kept_as_history_and_take_effect(recipient):
    PushSubscription.objects.create(
        user=recipient, endpoint="https://fcm.googleapis.com/fcm/send/1", p256dh="k", auth="a"
    )
    services.set_consent(recipient, "push", True)
    services.set_consent(recipient, "push", True)  # repeating the same answer adds nothing
    services.set_consent(recipient, "push", False)
    assert list(Consent.objects.filter(user=recipient).values_list("granted", flat=True)) == [False, True]
    assert not PushSubscription.objects.exists()
    services.set_consent(recipient, "email_alerts", False)
    recipient.refresh_from_db()
    assert recipient.alert_email is False and not services.has_consent(recipient, "email_alerts")


def test_consent_page_agree_and_withdraw(client, recipient):
    client.force_login(recipient)
    page = client.get("/en/settings/privacy/").content.decode()
    assert "Using my location to sort food" in page and "Not asked yet" in page and "On from sign-up" in page
    client.post("/en/settings/privacy/consent/", {"purpose": "location", "granted": "yes"})
    client.post("/en/settings/privacy/consent/", {"purpose": "location", "granted": "no"})
    assert not services.has_consent(recipient, "location")
    assert "Withdrawn on" in client.get("/en/settings/privacy/").content.decode()


def test_withdrawn_location_is_never_used(client, recipient, make_listing):
    make_listing()
    client.force_login(recipient)
    assert client.post("/en/settings/privacy/consent/location/").status_code == 204  # the button was pressed
    assert services.has_consent(recipient, "location")
    services.set_consent(recipient, "location", False)
    client.post("/en/settings/privacy/consent/location/")  # an old tab must not undo the withdrawal
    assert not services.has_consent(recipient, "location")
    page = client.get("/en/food/?lat=7.29&lng=80.63").content.decode()
    assert "data-geo-button" not in page and " km</span>" not in page


def test_opening_a_link_with_a_location_records_no_consent(client, recipient, make_listing):
    make_listing()
    client.force_login(recipient)
    page = client.get("/en/food/?lat=7.29&lng=80.63").content.decode()
    assert not Consent.objects.filter(user=recipient).exists()
    assert " km</span>" in page  # the link still sorts by distance, as it does for guests
    assert "data-consent-url" in page  # pressing the button is what records it


def test_email_alert_choice_in_settings_is_recorded_as_consent(client, recipient, kandy):
    client.force_login(recipient)
    client.post("/en/settings/", {"section": "alerts", "a-alert_districts": [kandy.pk]})  # email unticked
    latest = services.latest_consent(recipient, "email_alerts")
    assert latest is not None and latest.granted is False


# ---------- download my data ----------


def test_export_needs_a_fresh_sign_in(client, recipient):
    client.force_login(recipient)
    response = client.post("/en/settings/privacy/export/")
    assert response.status_code == 302 and "reauthenticate" in response["Location"]
    assert not DataExport.objects.exists()


def test_export_contains_my_data_and_only_i_can_download_it(
    client, recipient, make_listing, make_user, django_capture_on_commit_callbacks
):
    listing = make_listing()
    create_request(recipient, listing.pk, 1, message="For my mother")
    reauthed(client, recipient)
    with django_capture_on_commit_callbacks(execute=True):
        client.post("/en/settings/privacy/export/")
    export = DataExport.objects.get()
    assert export.status == DataExport.Status.READY and export.expires_at > timezone.now() + timedelta(hours=47)
    assert Notification.objects.filter(user=recipient, kind="export_ready").exists()
    assert str(Path(export.path)).startswith(str(Path(export.path).parents[1]))
    response = client.get(f"/en/settings/privacy/export/{export.token}/")
    data = json.loads(b"".join(response.streaming_content))
    assert data["account"]["email"] == recipient.email
    assert data["requests_made"][0]["message"] == "For my mother" and data["requests_made"][0]["donor"] == "Dana Donor"
    assert "contact_phone" not in json.dumps(data["requests_made"])  # other people's contact details stay out
    client.force_login(make_user(email="other@e2e.example.test"))
    assert client.get(f"/en/settings/privacy/export/{export.token}/").status_code == 404


def test_export_files_are_not_in_the_public_media_folder(settings, recipient):
    export = services.build(DataExport.objects.create(user=recipient))
    assert not str(Path(export.path).resolve()).startswith(str(Path(settings.MEDIA_ROOT).resolve()))


def test_expired_exports_are_gone(client, recipient):
    export = services.build(DataExport.objects.create(user=recipient))
    DataExport.objects.filter(pk=export.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
    client.force_login(recipient)
    assert client.get(f"/en/settings/privacy/export/{export.token}/").status_code == 404


def test_one_export_an_hour(recipient):
    first = services.request_export(recipient)
    assert services.request_export(recipient).pk == first.pk


def test_a_lost_or_failed_export_can_be_asked_for_again(recipient):
    first = services.request_export(recipient)
    DataExport.objects.filter(pk=first.pk).update(created_at=timezone.now() - timedelta(minutes=11))
    second = services.request_export(recipient)
    assert second.pk != first.pk
    DataExport.objects.filter(pk=second.pk).update(status=DataExport.Status.FAILED)
    assert services.request_export(recipient).pk not in (first.pk, second.pk)
    assert DataExport.objects.count() == 1  # the lost and failed ones are gone, so the page shows one file


# ---------- delete my account ----------


def test_deleting_needs_a_fresh_sign_in_and_the_email_typed(client, recipient):
    client.force_login(recipient)
    assert "reauthenticate" in client.get("/en/settings/privacy/delete/")["Location"]
    reauthed(client, recipient)
    page = client.post("/en/settings/privacy/delete/", {"confirm": "wrong@example.com"}).content.decode()
    assert "Type your email address exactly" in page
    recipient.refresh_from_db()
    assert recipient.is_active


def test_deleting_an_account_ends_handovers_and_removes_personal_data(
    client, recipient, make_listing, make_ngo, kandy, admin_user
):
    listing = make_listing(quantity="10")
    pending = create_request(recipient, listing.pk, 2, message="Private message")
    other_listing = make_listing(title="Bread")
    done = create_request(recipient, other_listing.pk, 1)
    respond(other_listing.donor, done.pk, accept=True)
    change_status(other_listing.donor, done.pk, S.COMPLETED)
    rate(recipient, done.pk, 5, "Lovely people")
    rate(other_listing.donor, done.pk, 4, "Polite")
    file_report(recipient, "listing", listing.pk, "Looks old")
    submit_feedback(recipient, "My private feedback")
    event = create_event(
        make_ngo(), EventInput("Drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1))
    )
    join_event(recipient, event.pk)
    subscribe(recipient.email)
    EmailAddress.objects.create(user=recipient, email="second@e2e.example.test", verified=True)
    subscribe("second@e2e.example.test")
    EmailAddress.objects.create(user=recipient, email="notmine@e2e.example.test", verified=False)
    subscribe("notmine@e2e.example.test")  # never proved to be theirs, so it is left alone
    subscribe("other@e2e.example.test")
    notify(recipient, "ngo_approved")
    PushSubscription.objects.create(
        user=recipient, endpoint="https://fcm.googleapis.com/fcm/send/x", p256dh="k", auth="a"
    )
    services.set_consent(recipient, "push", True)
    recipient.phone = "0771234567"
    recipient.save()

    reauthed(client, recipient)
    response = client.post("/en/settings/privacy/delete/", {"confirm": recipient.email.upper()})
    assert response.status_code == 302

    pending.refresh_from_db()
    assert pending.status == S.CANCELLED and pending.message == ""
    listing.refresh_from_db()
    assert listing.quantity_available == 10  # the held food went back on offer
    gone = User.objects.get(pk=recipient.pk)
    assert gone.name == "Deleted member" and gone.email.endswith("@deleted.invalid") and not gone.is_active
    assert gone.phone == "" and not gone.has_usable_password()
    assert not EmailAddress.objects.filter(user=gone).exists()
    for model in (Notification, PushSubscription, Consent):
        assert not model.objects.filter(user=gone).exists()
    assert not gone.feedback.exists() and not gone.event_signups.exists()
    assert set(EventSubscriber.objects.values_list("email", flat=True)) == {
        "notmine@e2e.example.test",
        "other@e2e.example.test",
    }
    given = Rating.objects.get(rater=gone)
    assert given.score == 5 and given.comment == ""  # stays, anonymised
    assert Rating.objects.get(ratee=gone).score == 4
    assert Report.objects.get().reporter is None
    assert AuditLog.objects.filter(action="user.erase", target_id=str(gone.pk)).exists()
    assert client.get("/en/dashboard/").status_code == 302  # signed out
    assert client.get(f"/en/people/{gone.pk}/").status_code == 404


def test_deleting_an_ngo_clears_event_contacts_photos_and_event_emails(
    make_ngo, kandy, mailoutbox, django_capture_on_commit_callbacks
):
    ngo = make_ngo()
    address = ngo.email
    details = {"contact_phone": "0771234567", "contact_email": address}
    when = timezone.now() + timedelta(days=1)
    live = create_event(ngo, EventInput("Drive", "food_drive", kandy, "Hall", when, **details))
    called_off = create_event(ngo, EventInput("Old", "food_drive", kandy, "Hall", when, **details))
    cancel_event(ngo, called_off.pk)
    add_images(ngo, live.pk, [photo()])
    add_images(ngo, called_off.pk, [photo()])
    files = [Path(i.image.path) for i in EventImage.objects.filter(event__owner=ngo)]
    assert len(files) == 2 and all(f.exists() for f in files)
    subscribe(address)

    services.erase_account(ngo)

    for event in CommunityEvent.objects.filter(owner=ngo):
        assert (event.contact_phone, event.contact_email) == ("", "")
    assert not EventImage.objects.filter(event__owner=ngo).exists()
    assert not any(f.exists() for f in files)
    assert not EventSubscriber.objects.exists()
    mailoutbox.clear()
    confirm(subscribe("still@e2e.example.test"))
    other = make_ngo(email="other-ngo@e2e.example.test", org_name="Other")
    with django_capture_on_commit_callbacks(execute=True):
        create_event(other, EventInput("Next", "food_drive", kandy, "Hall", when))
    sent_to = [to for message in mailoutbox for to in message.to]
    assert "still@e2e.example.test" in sent_to  # event emails do go out
    assert address not in sent_to


def test_deleting_a_donor_closes_their_food_and_wipes_private_details(make_listing, recipient):
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    respond(listing.donor, request.pk, accept=True)
    services.erase_account(listing.donor)
    listing.refresh_from_db()
    request.refresh_from_db()
    assert listing.status == Listing.Status.CLOSED and request.status == S.CANCELLED
    assert listing.pickup_address == "" and listing.contact_phone == "" and not ListingImage.objects.exists()


def test_the_admin_account_cannot_be_deleted_this_way(admin_user):
    from apps.core.errors import NotAllowed

    with pytest.raises(NotAllowed):
        services.erase_account(admin_user)


# ---------- retention ----------


def test_retention_rules(make_listing, recipient):
    from apps.privacy.tasks import apply_retention

    now = timezone.now()
    old_note = notify(recipient, "ngo_approved")
    Notification.objects.filter(pk=old_note.pk).update(created_at=now - timedelta(days=181))
    keep_note = notify(recipient, "feedback_replied")
    stale = make_listing(title="Stale")
    Listing.objects.filter(pk=stale.pk).update(status=Listing.Status.EXPIRED, expires_at=now - timedelta(days=91))
    fresh = make_listing(title="Fresh")
    export = services.build(DataExport.objects.create(user=recipient))
    DataExport.objects.filter(pk=export.pk).update(expires_at=now - timedelta(hours=1))
    AuditLog.objects.create(action="x", target_type="t", target_id="1", target_repr="r")
    AuditLog.objects.update(created_at=now - timedelta(days=800))
    ContactMessage.objects.create(name="A", email="a@example.com", message="Hello there")
    ContactMessage.objects.update(created_at=now - timedelta(days=400))

    done = apply_retention()
    assert done["notifications"] == 1 and Notification.objects.filter(pk=keep_note.pk).exists()
    assert done["expired_listing_photos"] == 1 and fresh.images.count() == 1
    stale.refresh_from_db()
    assert stale.pickup_address == "" and stale.contact_phone == ""
    assert done["data_exports"] == 1 and not Path(export.path).exists()
    assert done["audit_entries"] == 1 and done["contact_messages"] == 1


# ---------- security ----------

GUEST_ONLY_302 = [
    "/en/dashboard/",
    "/en/requests/",
    "/en/notifications/",
    "/en/settings/",
    "/en/settings/privacy/",
    "/en/feedback/",
    "/en/food/new/",
    "/en/events/new/",
]


@pytest.mark.parametrize("path", GUEST_ONLY_302)
def test_guests_are_sent_to_sign_in(client, path):
    response = client.get(path)
    assert response.status_code == 302 and "/accounts/login/" in response["Location"]


def test_access_control_matrix(client, make_listing, recipient, make_user, make_ngo, kandy):
    """Who may open what. Strangers get 404 (not 403), so they cannot even learn that a record exists."""
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    ngo = make_ngo()
    event = create_event(ngo, EventInput("Drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1)))
    other_donor = make_user(email="d2@e2e.example.test", role="donor")
    stranger = make_user(email="s@e2e.example.test")
    cases = [
        (listing.donor, f"/en/food/{listing.pk}/edit/", 200),
        (other_donor, f"/en/food/{listing.pk}/edit/", 404),
        (recipient, f"/en/food/{listing.pk}/edit/", 403),
        (recipient, f"/en/requests/{request.pk}/", 200),
        (listing.donor, f"/en/requests/{request.pk}/", 200),
        (stranger, f"/en/requests/{request.pk}/", 404),
        (ngo, f"/en/events/{event.pk}/edit/", 200),
        (ngo, f"/en/events/{event.pk}/attendees/", 200),
        (stranger, f"/en/events/{event.pk}/edit/", 404),
        (stranger, f"/en/events/{event.pk}/attendees/", 404),
        (recipient, "/en/food/new/", 403),
        (stranger, "/en/admin/", 302),
    ]
    for user, path, expected in cases:
        client.force_login(user)
        assert client.get(path).status_code == expected, (user.email, path)


def test_posts_need_a_csrf_token(make_listing, recipient):
    from django.test import Client

    strict = Client(enforce_csrf_checks=True)
    strict.force_login(recipient)
    listing = make_listing()
    assert strict.post(f"/en/food/{listing.pk}/request/", {"quantity": "1"}).status_code == 403
    assert not FoodRequest.objects.exists()


def test_requesting_food_is_rate_limited(client, make_user, make_listing):
    from apps.core.ratelimit import allow

    person = make_user(email="busy@e2e.example.test")
    for _ in range(30):
        allow(f"request:{person.pk}", 30, 3600)
    listing = make_listing()
    client.force_login(person)
    page = client.post(f"/en/food/{listing.pk}/request/", {"quantity": "1"}, follow=True).content.decode()
    assert "Too many requests" in page and not FoodRequest.objects.exists()


def test_security_headers(client):
    response = client.get("/en/")
    assert "frame-ancestors 'none'" in response["Content-Security-Policy"]
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert response["Cross-Origin-Opener-Policy"] == "same-origin"
    assert "camera=()" in response["Permissions-Policy"]
    assert response.cookies.get("csrftoken") is None or response.cookies["csrftoken"]["httponly"]


def test_security_txt(client):
    text = client.get("/.well-known/security.txt").content.decode()
    assert text.startswith("Contact: mailto:") and "Expires: " in text


def test_too_many_files_in_one_form_are_refused(client, donor, kandy):
    from tests.unit.conftest import photo

    client.force_login(donor)
    response = client.post("/en/food/new/", {"title": "x", "photos": [photo(f"{i}.png") for i in range(6)]})
    assert response.status_code == 400


@pytest.mark.parametrize("path", ["/en/", "/en/food/", "/en/events/", "/en/ngos/", "/en/about/", "/health/"])
def test_read_only_pages_refuse_other_methods(client, path):
    assert client.post(path).status_code == 405
    assert client.head(path).status_code in (200, 302)


def test_cookies_are_secure_on_https(client):
    response = client.post("/set-theme/", {"theme": "dark"}, secure=True)
    assert response.cookies["theme"]["secure"]


# ---------- Behind nginx: each visitor has their own limits ----------

PROXY = "172.18.0.5"  # the only address Django sees behind nginx; the visitor is the last X-Forwarded-For entry


@pytest.fixture
def behind_nginx(settings):
    from config.settings import prod

    cache.clear()
    settings.ALLAUTH_TRUSTED_PROXY_COUNT = getattr(prod, "ALLAUTH_TRUSTED_PROXY_COUNT", 0)
    return settings


def _from(address: str) -> dict:
    return {"REMOTE_ADDR": PROXY, "HTTP_X_FORWARDED_FOR": address}


def _contact(client, **meta) -> bool:
    data = {"name": "Visitor", "email": "visitor@e2e.example.test", "message": "A message long enough to send."}
    return client.post("/en/contact/", data, **meta).status_code == 302


def test_two_visitors_behind_nginx_have_separate_limits(client, behind_nginx):
    assert [_contact(client, **_from("203.0.113.1")) for _ in range(6)] == [True] * 5 + [False]
    assert _contact(client, **_from("203.0.113.2"))


def test_a_visitor_cannot_forge_their_address(client, behind_nginx):
    # nginx adds the real address at the end, so whatever the visitor sends in front of it is ignored.
    sent = [_contact(client, **_from(f"198.51.100.{n}, 203.0.113.1")) for n in range(6)]
    assert sent == [True] * 5 + [False]


def test_the_header_is_ignored_without_a_proxy(client, settings):
    cache.clear()
    sent = [_contact(client, REMOTE_ADDR=PROXY, HTTP_X_FORWARDED_FOR=f"203.0.113.{n}") for n in range(6)]
    assert sent == [True] * 5 + [False]


def test_failed_sign_ins_are_limited_per_visitor(client, behind_nginx):
    behind_nginx.ACCOUNT_RATE_LIMITS = {"login_failed": "10/m/ip"}  # off in the other tests

    def sign_in(address: str, number: int) -> bool:
        data = {"login": f"nobody{number}@e2e.example.test", "password": "not-the-one"}  # allow-secret
        page = client.post("/en/accounts/login/", data, **_from(address)).content.decode()
        return "Too many failed login attempts" not in page

    assert [sign_in("203.0.113.1", n) for n in range(11)] == [True] * 10 + [False]
    assert sign_in("203.0.113.2", 11)


# ---------- a recipient's public profile ----------


@pytest.fixture
def rated_recipient(recipient, make_listing):
    """A recipient with a district, a photo and a rating comment from a donor they asked."""
    recipient.avatar = photo("face.png")
    recipient.save()
    listing = make_listing(title="Bread")
    done = create_request(recipient, listing.pk, 1)
    respond(listing.donor, done.pk, accept=True)
    change_status(listing.donor, done.pk, S.COMPLETED)
    rate(listing.donor, done.pk, 4, "Waits at the blue gate")
    return recipient


def _private_parts(person):
    return ["Ravi Recipient", "Kandy", "blue gate", person.avatar.url]


@pytest.mark.parametrize("viewer", ["guest", "another recipient", "a donor without a request"])
def test_others_see_little_of_a_recipient(client, rated_recipient, make_user, viewer):
    if viewer == "another recipient":
        client.force_login(make_user(email="nosy@e2e.example.test"))
    elif viewer == "a donor without a request":
        client.force_login(make_user(email="stranger@e2e.example.test", role=User.Role.DONOR))
    page = client.get(f"/en/people/{rated_recipient.pk}/").content.decode()
    main = page[page.index("<main") : page.index("</main>")]
    assert "Ravi" in main and "Recipient" in main and "member since" in main and "4.0" in main
    assert "handover" not in main  # how often they received food is not shown
    for private in _private_parts(rated_recipient):
        assert private not in (page if private != "Kandy" else main), private  # the whole page, tab title included


@pytest.mark.parametrize("viewer", ["themself", "the admin", "their donor"])
def test_the_recipient_admin_and_their_donor_see_the_whole_profile(client, rated_recipient, admin_user, viewer):
    who = {"themself": rated_recipient, "the admin": admin_user}.get(viewer) or User.objects.get(
        email="donor@e2e.example.test"
    )
    client.force_login(who)
    page = client.get(f"/en/people/{rated_recipient.pk}/").content.decode()
    for private in _private_parts(rated_recipient):
        assert private in page[page.index("<main") : page.index("</main>")], private


def test_donor_profiles_are_unchanged(client, donor):
    page = client.get(f"/en/people/{donor.pk}/").content.decode()
    assert "Dana Donor" in page and "· Kandy ·" in page


def test_the_privacy_page_says_what_is_public(client):
    assert "public profile shows other people only" in client.get("/en/privacy/").content.decode()


# ---------- push services ----------

PUSH_OK = [
    "https://fcm.googleapis.com/fcm/send/abc",
    "https://jmt17.google.com/fcm/send/abc",
    "https://updates.push.services.mozilla.com/wpush/v2/abc",
    "https://web.push.apple.com/abc",
    "https://wns2-par02p.notify.windows.com/w/?token=abc",
    "https://fcm.googleapis.com:443/fcm/send/abc",
]
PUSH_BAD = [
    "http://fcm.googleapis.com/x",
    "https://evil.example/x",
    "https://127.0.0.1/x",
    "https://db:5432/x",
    "https://fcm.googleapis.com.evil.example/x",
    "https://evilnotify.windows.com/x",
    "https://google.com/x",
    "https://user@fcm.googleapis.com/x",
    "https://evil.example\\@fcm.googleapis.com/x",
    "https://fcm.googleapis.com:8443/x",
    "https://fcm.googleapis.com/" + "a" * 1000,
]


def _subscribe_browser(client, endpoint):
    body = json.dumps({"endpoint": endpoint, "keys": {"p256dh": "k", "auth": "a"}})
    return client.post("/en/notifications/push/subscribe/", body, content_type="application/json")


@pytest.mark.parametrize("endpoint", PUSH_OK)
def test_known_push_services_are_accepted(client, recipient, endpoint):
    client.force_login(recipient)
    assert _subscribe_browser(client, endpoint).status_code == 200
    assert PushSubscription.objects.get().endpoint == endpoint


@pytest.mark.parametrize("endpoint", PUSH_BAD)
def test_other_push_addresses_are_refused(client, recipient, endpoint):
    client.force_login(recipient)
    assert _subscribe_browser(client, endpoint).status_code == 400
    assert not PushSubscription.objects.exists()


def test_a_refused_push_service_is_logged_by_host_name_only(client, recipient, caplog):
    client.force_login(recipient)
    _subscribe_browser(client, "https://user@Evil.example\n/private-token")
    record = next(r for r in caplog.records if r.getMessage() == "push service refused")
    assert record.host == "evil.example"
    assert "private-token" not in str(vars(record))


def test_the_worker_never_posts_to_an_unknown_address(recipient, settings):
    settings.VAPID_PRIVATE_KEY = "test-private-key"
    PushSubscription.objects.create(user=recipient, endpoint="https://evil.example/x", p256dh="k", auth="a")
    PushSubscription.objects.create(user=recipient, endpoint=PUSH_OK[0], p256dh="k", auth="a")
    note = Notification.objects.create(user=recipient, kind="ngo_approved")
    with mock.patch("pywebpush.webpush") as sent:
        send_push(note.pk)
    assert [call.kwargs["subscription_info"]["endpoint"] for call in sent.call_args_list] == [PUSH_OK[0]]
