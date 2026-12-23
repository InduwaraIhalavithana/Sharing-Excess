"""Phase 5: background jobs, emails, food alerts, browser push, reminders, live updates and metrics.
Celery runs tasks inline in tests (CELERY_TASK_ALWAYS_EAGER), so each test sees a job's effect at once."""

import logging
from datetime import timedelta
from unittest import mock

import pytest
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser
from django.contrib.gis.geos import Point
from django.core import mail
from django.utils import timezone

from apps.accounts.models import User
from apps.core.models import IdempotencyKey
from apps.events.models import CommunityEvent, EventImage, EventSignup, EventSubscriber
from apps.events.services import EventInput, create_event, join_event
from apps.geo.models import District
from apps.listings.models import Listing
from apps.notifications.models import Notification, PushSubscription
from apps.notifications.services import notify
from apps.organisations.models import NgoProfile
from apps.requests.models import FoodRequest
from apps.requests.services import create_request, respond
from tests.unit.conftest import photo

pytestmark = pytest.mark.django_db
S = FoodRequest.Status


def district(name: str) -> District:
    return District.objects.get(name=name)


# ---------- email ----------


def test_important_notifications_are_emailed_in_the_readers_language(recipient, django_capture_on_commit_callbacks):
    recipient.language = "si"
    recipient.save()
    with django_capture_on_commit_callbacks(execute=True):
        notify(recipient, "ngo_approved")
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == [recipient.email] and "ඔබගේ සංවිධානය අනුමත කර ඇත" in message.subject
    html = message.alternatives[0][0]
    assert "http://localhost:8200/si/" in message.body and '<a class="btn"' in html


def test_minor_notifications_are_not_emailed(recipient, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        notify(recipient, "rating_received", stars=5, food="Rice")
        notify(recipient, "request_collected", who="Dana", food="Rice")
    assert mail.outbox == []


def test_food_alert_emails_follow_the_persons_choice(recipient, django_capture_on_commit_callbacks):
    params = {"food": "Rice", "qty": "2", "unit": "kg", "area": "Town", "district": "kandy"}
    with django_capture_on_commit_callbacks(execute=True):
        notify(recipient, "food_alert", "/food/1/", **params)
    assert len(mail.outbox) == 1 and "Kandy" in mail.outbox[0].body
    recipient.alert_email = False
    recipient.save()
    with django_capture_on_commit_callbacks(execute=True):
        notify(recipient, "food_alert", "/food/1/", **params)
    assert len(mail.outbox) == 1


def test_sign_up_codes_go_through_the_email_queue(client, kandy):
    with mock.patch("apps.notifications.tasks.send_email.delay", wraps=lambda *a: None) as queued:
        client.post(
            "/en/accounts/signup/",
            {
                "name": "Q",
                "email": "q@e2e.example.test",
                "password1": "rice-and-curry-42",
                "password2": "rice-and-curry-42",
                "role": "recipient",
                "district": kandy.pk,
            },
        )
    assert queued.call_count == 1 and queued.call_args.args[0] == "q@e2e.example.test"


# ---------- food alerts ----------


def test_new_food_alerts_people_whose_choices_match(
    make_listing, make_user, make_ngo, kandy, django_capture_on_commit_callbacks
):
    galle = district("Galle")
    own = make_user(email="own@e2e.example.test")  # no choices: their own district (Kandy)
    picked = make_user(email="picked@e2e.example.test", district=galle)
    picked.alert_districts.set([kandy])
    near = make_user(email="near@e2e.example.test", district=district("Matale"), alert_radius_km=100)
    far = make_user(email="far@e2e.example.test", district=district("Jaffna"), alert_radius_km=25)
    wrong_kind = make_user(email="kind@e2e.example.test", alert_categories=["bakery"])
    other_district = make_user(email="other@e2e.example.test", district=galle)
    pending = make_ngo(email="pending@e2e.example.test", status=NgoProfile.Status.PENDING)
    approved = make_ngo(email="approved@e2e.example.test")
    with django_capture_on_commit_callbacks(execute=True):
        listing = make_listing(category="cooked_meals")
    alerted = set(Notification.objects.filter(kind="food_alert").values_list("user__email", flat=True))
    assert alerted == {own.email, picked.email, near.email, approved.email}
    assert far.email not in alerted and wrong_kind.email not in alerted and other_district.email not in alerted
    assert pending.email not in alerted and listing.donor.email not in alerted


# ---------- browser push ----------


@pytest.fixture
def push_keys(settings):
    settings.VAPID_PRIVATE_KEY = "test-private-key"
    settings.VAPID_PUBLIC_KEY = "BTestPublicKey"


def test_push_goes_to_each_browser_and_dead_ones_are_removed(recipient, push_keys, django_capture_on_commit_callbacks):
    from pywebpush import WebPushException

    alive = PushSubscription.objects.create(
        user=recipient, endpoint="https://fcm.googleapis.com/fcm/send/alive", p256dh="k", auth="a"
    )
    gone = PushSubscription.objects.create(
        user=recipient, endpoint="https://fcm.googleapis.com/fcm/send/gone", p256dh="k", auth="a"
    )
    flaky = PushSubscription.objects.create(
        user=recipient, endpoint="https://fcm.googleapis.com/fcm/send/flaky", p256dh="k", auth="a"
    )

    def fake_webpush(subscription_info, data, **kwargs):
        endpoint = subscription_info["endpoint"]
        if endpoint.endswith("gone"):
            raise WebPushException("gone", response=mock.Mock(status_code=410))
        if endpoint.endswith("flaky"):
            raise WebPushException("busy", response=mock.Mock(status_code=503))
        assert '"title": "Your organisation is approved"' in data

    with (
        mock.patch("pywebpush.webpush", side_effect=fake_webpush) as sent,
        django_capture_on_commit_callbacks(execute=True),
    ):
        notify(recipient, "ngo_approved")
    assert sent.call_count == 3
    assert set(PushSubscription.objects.values_list("pk", flat=True)) == {alive.pk, flaky.pk}
    alive.refresh_from_db()
    assert alive.last_used_at is not None and gone.pk is not None


def test_saving_and_removing_a_browser_subscription(client, recipient):
    client.force_login(recipient)
    bad = client.post(
        "/en/notifications/push/subscribe/",
        '{"endpoint": "http://insecure", "keys": {}}',
        content_type="application/json",
    )
    assert bad.status_code == 400
    sub = '{"endpoint": "https://fcm.googleapis.com/fcm/send/1", "keys": {"p256dh": "abc", "auth": "def"}}'
    assert client.post("/en/notifications/push/subscribe/", sub, content_type="application/json").json() == {"ok": True}
    recipient.refresh_from_db()
    assert recipient.alert_push and PushSubscription.objects.get().p256dh == "abc"
    client.post(
        "/en/notifications/push/unsubscribe/",
        '{"endpoint": "https://fcm.googleapis.com/fcm/send/1"}',
        content_type="application/json",
    )
    recipient.refresh_from_db()
    assert not recipient.alert_push and not PushSubscription.objects.exists()


def test_the_service_worker_is_served_from_the_root(client):
    response = client.get("/sw.js")
    assert response["Content-Type"].startswith("application/javascript")
    assert response["Service-Worker-Allowed"] == "/" and "showNotification" in response.content.decode()


def test_settings_show_the_push_switch_only_with_keys(client, recipient, push_keys):
    client.force_login(recipient)
    assert 'data-key="BTestPublicKey"' in client.get("/en/settings/").content.decode()


def test_vapid_keys_are_added_once(tmp_path, settings):
    from django.core.management import call_command

    settings.BASE_DIR = tmp_path
    (tmp_path / ".env").write_text("SECRET_KEY=x\n", encoding="utf-8")
    call_command("vapid_keys")
    first = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "VAPID_PUBLIC_KEY=B" in first and "VAPID_PRIVATE_KEY=" in first
    call_command("vapid_keys")
    assert (tmp_path / ".env").read_text(encoding="utf-8") == first  # existing keys are never replaced


# ---------- events: subscriber emails and photos ----------


def test_subscribers_get_an_email_with_a_working_unsubscribe_link(
    client, make_ngo, kandy, django_capture_on_commit_callbacks
):
    EventSubscriber.objects.create(email="fan@example.com", confirmed_at=timezone.now())
    with django_capture_on_commit_callbacks(execute=True):
        create_event(
            make_ngo(), EventInput("Rice drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1))
        )
    assert len(mail.outbox) == 1 and "Rice drive" in mail.outbox[0].subject
    link = next(w for w in mail.outbox[0].body.split() if "unsubscribe" in w)
    path = link.replace("http://localhost:8200", "")
    assert client.get(path).status_code == 200 and EventSubscriber.objects.exists()  # opening the link changes nothing
    assert client.post(path).status_code == 302 and not EventSubscriber.objects.exists()
    assert client.get("/en/events/unsubscribe/?t=forged").status_code == 404


def test_event_photos_up_to_three(client, make_ngo, kandy):
    ngo = make_ngo()
    client.force_login(ngo)
    start = (timezone.localtime() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
    data = {"title": "Drive", "type": "food_drive", "starts_at": start, "district": kandy.pk, "location": "Hall"}
    client.post("/en/events/new/", {**data, "photos": [photo("a.png"), photo("b.png")]})
    event = CommunityEvent.objects.get()
    assert event.images.count() == 2 and event.images.first().image.name.endswith(".webp")
    client.post(f"/en/events/{event.pk}/edit/", {**data, "photos": [photo("c.png"), photo("d.png")]})
    assert event.images.count() == 2  # a fourth photo is refused
    client.post(f"/en/events/{event.pk}/photos/{event.images.first().pk}/remove/")
    assert EventImage.objects.count() == 1
    assert "gallery" in client.get(f"/en/events/{event.pk}/").content.decode()


# ---------- scheduled jobs ----------


def test_expiry_job(make_listing):
    from apps.requests.tasks import expire_listings

    listing = make_listing()
    Listing.objects.filter(pk=listing.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
    assert expire_listings() == 1
    listing.refresh_from_db()
    assert listing.status == Listing.Status.EXPIRED


def test_donors_are_reminded_once_about_waiting_requests(make_listing, recipient):
    from apps.requests.tasks import answer_reminders

    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    assert answer_reminders() == 0  # too new
    FoodRequest.objects.filter(pk=request.pk).update(created_at=timezone.now() - timedelta(hours=3))
    assert answer_reminders() == 1
    assert answer_reminders() == 0
    assert Notification.objects.filter(user=listing.donor, kind="answer_reminder").count() == 1


def test_recipients_are_reminded_once_to_collect(make_listing, recipient):
    from apps.requests.tasks import pickup_reminders

    listing = make_listing(hours=6)
    request = create_request(recipient, listing.pk, 1)
    respond(listing.donor, request.pk, accept=True)
    assert pickup_reminders() == 0
    Listing.objects.filter(pk=listing.pk).update(expires_at=timezone.now() + timedelta(minutes=40))
    assert pickup_reminders() == 1 and pickup_reminders() == 0
    assert Notification.objects.filter(user=recipient, kind="pickup_reminder").exists()


def test_event_reminders_an_hour_before_and_at_the_start_once_each(make_ngo, kandy, recipient):
    from apps.events.tasks import event_reminders

    event = create_event(
        make_ngo(), EventInput("Drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1))
    )
    join_event(recipient, event.pk)
    assert event_reminders() == 0
    CommunityEvent.objects.filter(pk=event.pk).update(starts_at=timezone.now() + timedelta(minutes=40))
    assert event_reminders() == 1 and event_reminders() == 0
    CommunityEvent.objects.filter(pk=event.pk).update(starts_at=timezone.now() - timedelta(minutes=2))
    assert event_reminders() == 1 and event_reminders() == 0
    kinds = list(Notification.objects.filter(user=recipient).values_list("kind", flat=True))
    assert sorted(kinds) == ["event_reminder", "event_starting"]


def test_no_starting_message_for_an_event_long_started(make_ngo, kandy, recipient):
    from apps.events.tasks import event_reminders

    event = create_event(
        make_ngo(), EventInput("Drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1))
    )
    join_event(recipient, event.pk)
    CommunityEvent.objects.filter(pk=event.pk).update(starts_at=timezone.now() - timedelta(minutes=30))
    EventSignup.objects.update(reminded_hour_at=timezone.now())
    assert event_reminders() == 0


def test_daily_cleanup(make_user, recipient):
    from apps.accounts.tasks import daily_cleanup

    old = timezone.now() - timedelta(days=8)
    IdempotencyKey.objects.create(user=recipient, key="k", scope="s")
    IdempotencyKey.objects.update(created_at=timezone.now() - timedelta(days=2))
    never = User.objects.create_user(email="never@e2e.example.test", password="x-long-password", name="Never")
    User.objects.filter(pk=never.pk).update(date_joined=old)
    note = notify(recipient, "ngo_approved")
    Notification.objects.filter(pk=note.pk).update(read_at=timezone.now() - timedelta(days=200))
    result = daily_cleanup()
    assert result == {"idempotency_keys": 1, "unconfirmed_accounts": 1, "old_notifications": 1}
    assert User.objects.filter(pk=recipient.pk).exists()  # confirmed accounts stay


def test_stock_self_check_reports_drift(make_listing, recipient, caplog):
    from apps.listings.tasks import stock_self_check

    listing = make_listing(quantity="10")
    create_request(recipient, listing.pk, 3)
    assert stock_self_check() == 0
    Listing.objects.filter(pk=listing.pk).update(quantity_available=9)  # simulate a bug
    with caplog.at_level(logging.ERROR, logger="sharing_excess.jobs"):
        assert stock_self_check() == 1
    assert "stock drift" in caplog.text


def test_weekly_digest(make_listing, recipient):
    from apps.notifications.tasks import weekly_digest
    from apps.requests.services import change_status

    listing = make_listing(quantity="10")
    request = create_request(recipient, listing.pk, 4)
    respond(listing.donor, request.pk, accept=True)
    change_status(listing.donor, request.pk, S.COMPLETED)
    mail.outbox.clear()
    assert weekly_digest() == 1
    assert "Handovers completed: 1" in mail.outbox[0].subject and mail.outbox[0].to == [listing.donor.email]


def test_beat_schedule_names_real_tasks():
    from django.conf import settings

    from config.celery import app

    app.loader.import_default_modules()
    for entry in settings.CELERY_BEAT_SCHEDULE.values():
        assert entry["task"] in app.tasks, entry["task"]


# ---------- live updates over WebSockets ----------


async def connect(path: str, user=None) -> WebsocketCommunicator:
    from config.asgi import application

    communicator = WebsocketCommunicator(
        application, path, headers=[(b"origin", b"http://testserver"), (b"host", b"testserver")]
    )
    if user is not None:
        communicator.scope["user"] = user
    return communicator


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
async def test_listing_pages_receive_live_stock(make_listing):
    from apps.notifications import live

    listing = await sync_to_async(make_listing)(quantity="5")
    communicator = await connect(f"/ws/live/?lang=si&listing={listing.pk}")
    connected, _ = await communicator.connect()
    assert connected
    await sync_to_async(live.refresh_stock)(listing)
    html = await communicator.receive_from(timeout=2)
    assert f'id="stock-{listing.pk}"' in html and "ඉතිරියි" in html
    await communicator.disconnect()


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
async def test_people_receive_their_bell_and_donors_their_dashboard(make_listing, recipient):
    from apps.notifications import live

    listing = await sync_to_async(make_listing)()
    donor = await sync_to_async(lambda: listing.donor)()
    communicator = await connect("/ws/live/?lang=en&page=dashboard")
    communicator.scope["user"] = donor
    connected, _ = await communicator.connect()
    assert connected
    await sync_to_async(notify)(donor, "ngo_approved")
    await sync_to_async(live.refresh_user)(donor)
    first = await communicator.receive_from(timeout=2)
    second = await communicator.receive_from(timeout=2)
    assert 'id="bell"' in first and 'class="bell__count">1<' in first
    assert 'id="incoming"' in second and 'hx-trigger="load"' in second
    await communicator.disconnect()


@pytest.mark.asyncio
async def test_a_connection_with_nothing_to_listen_to_is_closed():
    communicator = await connect("/ws/live/?lang=en")
    communicator.scope["user"] = AnonymousUser()
    connected, _ = await communicator.connect()
    assert not connected


# ---------- metrics and tracing ----------


def test_metrics_need_the_token(client, settings, make_listing):
    make_listing()
    assert client.get("/metrics").status_code == 404
    settings.METRICS_TOKEN = "scrape-me"
    assert client.get("/metrics", HTTP_AUTHORIZATION="Bearer wrong").status_code == 404
    client.get("/en/")
    body = client.get("/metrics", HTTP_AUTHORIZATION="Bearer scrape-me").content.decode()
    assert "se_listings_available 1.0" in body and 'se_http_requests_total{method="GET",route="pages:home"' in body


def test_tracing_is_off_without_a_collector(monkeypatch):
    from config.telemetry import setup

    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    assert setup("test") is False


def test_point_helper_for_alerts():
    from apps.notifications.alerts import _km

    kandy, colombo = Point(80.6337, 7.2906, srid=4326), Point(79.8612, 6.9271, srid=4326)
    assert 90 < _km(kandy, colombo) < 100


@pytest.mark.parametrize("keys", ["[]", '"text"', "null", '{"p256dh": 5, "auth": "a"}', '{"p256dh": "a", "auth": {}}'])
def test_push_keys_of_the_wrong_type_are_refused(client, recipient, keys):
    client.force_login(recipient)
    body = f'{{"endpoint": "https://fcm.googleapis.com/fcm/send/1", "keys": {keys}}}'
    response = client.post("/en/notifications/push/subscribe/", body, content_type="application/json")
    assert response.status_code == 400
    assert not PushSubscription.objects.exists()
