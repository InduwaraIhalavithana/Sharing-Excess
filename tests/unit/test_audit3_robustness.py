"""Audit 3, fix phase 1: an odd notification row must not break the inbox, and the 500 page must follow the
reader's language and theme without touching the database."""

import logging

import pytest
from django.template import loader

from apps.core import views as core_views
from apps.notifications import kinds
from apps.notifications.models import Notification


def page(response) -> str:
    return response.content.decode()


@pytest.fixture(autouse=True)
def forget_warned_kinds():
    getattr(kinds, "_warned", set()).clear()
    yield
    getattr(kinds, "_warned", set()).clear()


# ---------- M3: the notifications page survives a kind it does not know ----------


def test_inbox_survives_an_unknown_kind(client, make_user):
    user = make_user()
    Notification.objects.create(user=user, kind="kind_from_the_future", params={"who": "Secret Person"})
    client.force_login(user)
    response = client.get("/en/notifications/")
    assert response.status_code == 200
    assert "This notification can no longer be shown." in page(response)
    assert "Secret Person" not in page(response)


def test_inbox_survives_missing_params_and_still_shows_good_rows(client, make_user):
    user = make_user()
    Notification.objects.create(user=user, kind="request_created", params={})  # needs who, qty, unit, food
    Notification.objects.create(user=user, kind="ngo_approved", params={})
    client.force_login(user)
    response = client.get("/en/notifications/")
    assert response.status_code == 200
    assert "Your organisation is approved" in page(response)
    assert "This notification can no longer be shown." in page(response)


@pytest.mark.parametrize(("lang", "word"), [("si", "දැනුම්දීම"), ("ta", "அறிவிப்பு")])
def test_the_fallback_line_is_translated(client, make_user, lang, word):
    user = make_user()
    Notification.objects.create(user=user, kind="kind_from_the_future")
    client.force_login(user)
    response = client.get(f"/{lang}/notifications/")
    assert response.status_code == 200
    assert "This notification can no longer be shown." not in page(response)
    assert word in page(response)


def test_one_warning_per_kind_and_no_personal_data(client, make_user, caplog):
    user = make_user(name="Private Name")
    for _ in range(3):
        Notification.objects.create(
            user=user, kind="kind_from_the_future", params={"who": "Secret Person", "reason": "Secret reason"}
        )
    Notification.objects.create(user=user, kind="request_created", params={"who": "Secret Person"})
    client.force_login(user)
    with caplog.at_level(logging.WARNING, logger="sharing_excess.notifications"):
        client.get("/en/notifications/")
        client.get("/en/notifications/")
    warnings = [r for r in caplog.records if r.name == "sharing_excess.notifications"]
    assert len(warnings) == 2  # one for the unknown kind, one for the kind with missing params
    assert {getattr(r, "kind", None) for r in warnings} == {"kind_from_the_future", "request_created"}
    logged = " ".join(r.getMessage() + str(vars(r)) for r in warnings)
    assert "Secret" not in logged and "Private Name" not in logged and user.email not in logged


def test_known_kinds_still_render_as_before():
    text = kinds.render("request_declined", {"food": "Rice", "reason": "Too far"})
    assert text.title == "Your request was declined" and text.body == "Rice. Reason: Too far"


# ---------- M4: the 500 page ----------


def error_request(rf, path="/en/", theme=None, lang_cookie=None):
    request = rf.get(path)
    if theme:
        request.COOKIES["theme"] = theme
    if lang_cookie:
        request.COOKIES["django_language"] = lang_cookie
    return request


@pytest.mark.parametrize(
    ("path", "lang", "heading"),
    [
        ("/en/find/", "en", "Something went wrong"),
        ("/si/find/", "si", "යමක් වැරදී ඇත"),
        ("/ta/find/", "ta", "ஏதோ தவறு நடந்தது"),
    ],
)
def test_the_500_page_follows_the_request_language(rf, path, lang, heading):
    # No `db` marker: any database query here would fail the test.
    response = core_views.server_error(error_request(rf, path))
    body = page(response)
    assert response.status_code == 500
    assert f'<html lang="{lang}"' in body and heading in body
    assert f'href="/{lang}/"' in body


def test_the_500_page_falls_back_to_the_language_cookie_then_english(rf):
    assert '<html lang="ta"' in page(core_views.server_error(error_request(rf, "/health/", lang_cookie="ta")))
    assert '<html lang="en"' in page(core_views.server_error(error_request(rf, "/health/", lang_cookie="xx")))


@pytest.mark.parametrize(("theme", "expected"), [("dark", 'data-theme="dark"'), ("light", 'data-theme="light"')])
def test_the_500_page_follows_the_theme(rf, theme, expected):
    assert expected in page(core_views.server_error(error_request(rf, "/si/", theme=theme)))


def test_the_500_page_ignores_an_unknown_theme_value(rf):
    body = page(core_views.server_error(error_request(rf, "/si/", theme='"><script>')))
    assert "data-theme" not in body and "<script>" not in body


def test_the_500_page_survives_a_failing_static_tag(rf, monkeypatch):
    def broken(path):
        raise ValueError("Missing staticfiles manifest entry")

    monkeypatch.setattr(core_views, "static", broken, raising=False)
    response = core_views.server_error(error_request(rf, "/si/"))
    assert response.status_code == 500 and "යමක් වැරදී ඇත" in page(response)


def test_the_500_page_survives_a_failing_template(rf, monkeypatch):
    def broken(name):
        raise RuntimeError("template engine down")

    monkeypatch.setattr(loader, "get_template", broken)
    response = core_views.server_error(error_request(rf, "/si/"))
    assert response.status_code == 500 and "Something went wrong" in page(response)


# ---------- M3 follow-up: a row that cannot be shown is never emailed or pushed ----------


@pytest.mark.parametrize(("kind", "params"), [("kind_from_the_future", {}), ("request_created", {})])
def test_a_row_that_cannot_be_shown_is_not_emailed(recipient, kind, params):
    from django.core import mail

    from apps.notifications.tasks import deliver

    note = Notification.objects.create(user=recipient, kind=kind, params=params)
    deliver(note.pk)
    assert mail.outbox == []


@pytest.mark.parametrize(("kind", "params"), [("kind_from_the_future", {}), ("request_created", {})])
def test_a_row_that_cannot_be_shown_is_not_pushed(recipient, settings, kind, params):
    from unittest import mock

    from apps.notifications.models import PushSubscription
    from apps.notifications.tasks import send_push

    settings.VAPID_PRIVATE_KEY = "test-private-key"
    PushSubscription.objects.create(
        user=recipient, endpoint="https://fcm.googleapis.com/fcm/send/abc", p256dh="k", auth="a"
    )
    note = Notification.objects.create(user=recipient, kind=kind, params=params)
    with mock.patch("pywebpush.webpush") as sent:
        send_push(note.pk)
    sent.assert_not_called()


def test_a_good_row_is_still_emailed(recipient):
    from django.core import mail

    from apps.notifications.tasks import deliver

    deliver(Notification.objects.create(user=recipient, kind="ngo_approved").pk)
    assert len(mail.outbox) == 1


# ---------- Low 4: the health check says why it failed (class name only), once per kind of failure ----------


class FakeDatabaseError(Exception):
    pass


@pytest.fixture
def health_logs(caplog):
    from apps.core import views

    getattr(views, "_health_reported", set()).clear()
    caplog.set_level(logging.WARNING, logger="sharing_excess.health")
    yield caplog
    getattr(views, "_health_reported", set()).clear()


def break_database(monkeypatch):
    def boom(*args, **kwargs):
        raise FakeDatabaseError("postgres://user:secret-pass@db:5432/sharing")  # the message must never be logged

    monkeypatch.setattr("apps.core.views.connection.cursor", boom)


def test_health_still_answers_503_with_the_same_json_when_the_database_is_down(client, monkeypatch, health_logs):
    break_database(monkeypatch)
    response = client.get("/health/")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "down", "cache": "ok"}


def test_health_logs_the_failing_check_and_class_name_but_not_the_message(client, monkeypatch, health_logs):
    break_database(monkeypatch)
    client.get("/health/")
    records = [r for r in health_logs.records if r.name == "sharing_excess.health"]
    assert len(records) == 1
    text = records[0].getMessage()
    assert "database" in text and "FakeDatabaseError" in text
    assert "secret-pass" not in text and "postgres://" not in text
    assert records[0].exc_info is None  # a traceback would carry the message


def test_health_does_not_repeat_the_same_warning_on_every_probe(client, monkeypatch, health_logs):
    break_database(monkeypatch)
    for _ in range(5):
        client.get("/health/")
    assert len([r for r in health_logs.records if r.name == "sharing_excess.health"]) == 1


def test_health_warns_again_after_the_check_recovered_and_failed_again(client, db, monkeypatch, health_logs):
    with monkeypatch.context() as broken:
        break_database(broken)
        client.get("/health/")
    assert client.get("/health/").status_code == 200  # recovered
    with monkeypatch.context() as broken_again:
        break_database(broken_again)
        client.get("/health/")
    assert len([r for r in health_logs.records if r.name == "sharing_excess.health"]) == 2


def test_health_logs_a_cache_failure_too(client, monkeypatch, health_logs):
    def boom(*args, **kwargs):
        raise ConnectionError("redis://:secret-pass@cache")

    monkeypatch.setattr("apps.core.views.cache.set", boom)
    response = client.get("/health/")
    assert response.status_code == 503 and response.json()["cache"] == "down"
    text = " ".join(r.getMessage() for r in health_logs.records if r.name == "sharing_excess.health")
    assert "cache" in text and "ConnectionError" in text and "secret-pass" not in text
