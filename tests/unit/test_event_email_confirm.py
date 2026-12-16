"""Event emails: nothing goes to an address until its owner has used the link sent to it and pressed Confirm."""

import re
from datetime import timedelta

import pytest
from django.core import mail, signing
from django.core.cache import cache
from django.utils import timezone

from apps.events.models import EventSubscriber
from apps.events.services import EventInput, create_event

pytestmark = pytest.mark.django_db
ADDRESS = "fan@example.com"


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()  # the subscribe form is rate-limited per visitor


@pytest.fixture
def send(client, django_capture_on_commit_callbacks):
    """Fill in the subscribe form; the emails it causes are sent before this returns."""

    def post(lang="en", email=ADDRESS):
        with django_capture_on_commit_callbacks(execute=True):
            return client.post(f"/{lang}/events/subscribe/", {"email": email}, follow=True)

    return post


@pytest.fixture
def publish(make_ngo, kandy, django_capture_on_commit_callbacks):
    def make():
        with django_capture_on_commit_callbacks(execute=True):
            create_event(
                make_ngo(), EventInput("Rice drive", "food_drive", kandy, "Hall", timezone.now() + timedelta(days=1))
            )

    return make


def confirm_link(message) -> str:
    link = re.search(r"http://\S+/events/confirm/\?t=\S+", message.body)
    assert link, message.body
    return link.group(0).replace("http://localhost:8200", "")


def test_an_unconfirmed_address_gets_no_event_emails(publish):
    EventSubscriber.objects.create(email=ADDRESS)  # also how an address subscribed before this step looks
    publish()
    assert mail.outbox == []


def test_subscribing_sends_only_a_confirmation_link(send):
    send()
    assert [m.to for m in mail.outbox] == [[ADDRESS]]
    assert "/en/events/confirm/?t=" in mail.outbox[0].body
    assert EventSubscriber.objects.get().confirmed_at is None


def test_the_button_confirms_and_event_emails_start(client, send, publish):
    send()
    link = confirm_link(mail.outbox[0])
    page = client.get(link)  # a mail scanner opening the link must not confirm
    assert page.status_code == 200 and ADDRESS in page.content.decode()
    assert EventSubscriber.objects.get().confirmed_at is None

    done = client.post(link, follow=True)
    assert "Confirmed." in done.content.decode()
    assert EventSubscriber.objects.get().confirmed_at is not None
    mail.outbox.clear()
    publish()
    assert [m.to for m in mail.outbox] == [[ADDRESS]] and "Rice drive" in mail.outbox[0].subject


def rejected(client, token: str) -> None:
    response = client.post(f"/en/events/confirm/?t={token}", follow=True)
    assert "expired or is not valid" in response.content.decode()
    assert not EventSubscriber.objects.filter(confirmed_at__isnull=False).exists()


def test_forged_old_and_unsubscribe_tokens_do_not_confirm(client, send, monkeypatch):
    send()
    token = confirm_link(mail.outbox[0]).split("?t=")[1]  # allow-secret
    rejected(client, "forged")
    rejected(client, signing.dumps(ADDRESS, salt="event-unsubscribe"))
    later = signing.time.time() + 8 * 24 * 3600
    monkeypatch.setattr(signing.time, "time", lambda: later)
    rejected(client, token)


def test_a_link_for_a_removed_address_does_not_bring_it_back(client, send):
    send()
    link = confirm_link(mail.outbox[0])
    EventSubscriber.objects.all().delete()
    assert "expired or is not valid" in client.post(link, follow=True).content.decode()
    assert not EventSubscriber.objects.exists()


def test_one_confirmation_email_an_hour_and_the_same_words_every_time(send):
    words = "Check your email and open the link to confirm."
    assert words in send().content.decode()
    assert words in send().content.decode()
    assert len(mail.outbox) == 1
    EventSubscriber.objects.update(requested_at=timezone.now() - timedelta(minutes=61))
    send()
    assert len(mail.outbox) == 2
    EventSubscriber.objects.update(confirmed_at=timezone.now(), requested_at=timezone.now() - timedelta(days=2))
    assert words in send().content.decode()
    assert len(mail.outbox) == 2  # nothing to confirm


@pytest.mark.parametrize(("lang", "words"), [("si", "තහවුරු"), ("ta", "உறுதிப்படுத்த")])
def test_the_confirmation_email_is_in_the_language_of_the_page(client, send, lang, words):
    send(lang)
    message = mail.outbox[0]
    assert words in message.subject and words in message.body and words in message.alternatives[0][0]
    assert f"/{lang}/events/confirm/?t=" in message.body
    assert words in client.get(confirm_link(message)).content.decode()


def test_an_unsubscribe_link_sent_before_this_step_still_works(client):
    EventSubscriber.objects.create(email=ADDRESS)
    token = signing.dumps(ADDRESS, salt="event-unsubscribe")  # the format in emails already sent
    assert client.post(f"/en/events/unsubscribe/?t={token}").status_code == 302
    assert not EventSubscriber.objects.exists()


def test_unconfirmed_addresses_are_removed_after_seven_days():
    from apps.privacy.tasks import apply_retention

    now = timezone.now()
    old = now - timedelta(days=8)
    for name, requested, confirmed in [
        ("never-asked", None, None),
        ("asked-long-ago", old, None),
        ("asked-again", now, None),
        ("confirmed", old, old),
    ]:
        EventSubscriber.objects.create(email=f"{name}@example.com", requested_at=requested, confirmed_at=confirmed)
    EventSubscriber.objects.update(created_at=old)
    EventSubscriber.objects.create(email="new@example.com")
    assert apply_retention()["unconfirmed_event_emails"] == 2
    assert sorted(EventSubscriber.objects.values_list("email", flat=True)) == [
        "asked-again@example.com",
        "confirmed@example.com",
        "new@example.com",
    ]
