"""Domain events, notifications, idempotency, the audit log and the admin actions."""

import logging

import pytest
from django.contrib.admin.sites import site
from django.contrib.messages.storage.fallback import FallbackStorage
from django.utils import translation

from apps.core import events
from apps.core.models import AuditLog, IdempotencyKey
from apps.core.services import audit, run_once
from apps.listings.models import Listing
from apps.notifications.kinds import KINDS, render
from apps.notifications.models import Notification
from apps.notifications.services import delete, mark_read, notify, unread_count
from apps.organisations.models import NgoProfile
from apps.reports.models import Report
from apps.requests.models import FoodRequest
from apps.requests.services import change_status, close_listing, create_request, respond

pytestmark = pytest.mark.django_db
S = FoodRequest.Status


# ---------- events ----------


def test_handlers_run_only_after_commit(django_capture_on_commit_callbacks):
    seen = []
    events.subscribe("test_ping")(lambda **kw: seen.append(kw))
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        events.emit("test_ping", n=1)
    assert seen == [] and len(callbacks) == 1
    callbacks[0]()
    assert seen == [{"n": 1}]


def test_a_failing_handler_is_logged_and_others_still_run(caplog):
    seen = []

    def broken(**_):
        raise RuntimeError("boom")

    events.subscribe("test_boom")(broken)
    events.subscribe("test_boom")(lambda **kw: seen.append(1))
    with caplog.at_level(logging.ERROR, logger="sharing_excess.events"):
        events.dispatch("test_boom", {})
    assert seen == [1] and "event handler failed" in caplog.text


def test_subscribing_twice_registers_once():
    def handler(**_):
        return None

    events.subscribe("test_once")(handler)
    events.subscribe("test_once")(handler)
    assert events.handlers_for("test_once").count(handler) == 1


# ---------- notifications ----------


def test_a_request_notifies_the_donor_then_each_step_the_other_side(
    make_listing, recipient, django_capture_on_commit_callbacks
):
    listing = make_listing(quantity="4")
    with django_capture_on_commit_callbacks(execute=True):
        request = create_request(recipient, listing.pk, 2)
    note = Notification.objects.get(user=listing.donor)
    assert note.kind == "request_created" and note.params["who"] == recipient.name
    assert render(note.kind, note.params).body.startswith("2 portions of Rice and curry")
    with django_capture_on_commit_callbacks(execute=True):
        respond(listing.donor, request.pk, accept=True)
        change_status(recipient, request.pk, S.COLLECTED)
        change_status(recipient, request.pk, S.COMPLETED)
    assert list(Notification.objects.filter(user=recipient).values_list("kind", flat=True)) == ["request_accepted"]
    assert set(Notification.objects.filter(user=listing.donor).values_list("kind", flat=True)) == {
        "request_created",
        "request_collected",
        "request_completed",
    }


def test_declines_carry_the_reason_and_closing_by_the_admin_tells_the_donor(
    make_listing, recipient, admin_user, django_capture_on_commit_callbacks
):
    listing = make_listing()
    with django_capture_on_commit_callbacks(execute=True):
        create_request(recipient, listing.pk, 1)
        close_listing(admin_user, listing.pk, reason="Not food")
    declined = Notification.objects.get(user=recipient)
    assert declined.kind == "request_declined" and declined.params["reason"] == "Not food"
    removed = Notification.objects.get(user=listing.donor, kind="listing_removed")
    assert render(removed.kind, removed.params).body == "Rice and curry. Reason: Not food"


def test_ngo_decisions_are_notified(make_ngo, admin_user, django_capture_on_commit_callbacks):
    from apps.organisations.services import approve_ngo

    ngo = make_ngo(status=NgoProfile.Status.PENDING)
    with django_capture_on_commit_callbacks(execute=True):
        approve_ngo(admin_user, ngo.ngo_profile.pk)
    assert Notification.objects.get(user=ngo).kind == "ngo_approved"


@pytest.mark.parametrize("lang", ["en", "si", "ta"])
def test_every_kind_renders_in_every_language(lang):
    params = {
        "who": "Nimal",
        "qty": "2",
        "unit": "kg",
        "food": "Rice",
        "reason": "",
        "event": "Drive",
        "stars": 5,
        "area": "Peradeniya",
        "district": "kandy",
        "place": "Town hall",
    }
    with translation.override(lang):
        for kind in KINDS:
            text = render(kind, params)
            assert text.title and text.body and "%(" not in text.title + text.body


def test_reading_and_deleting_notifications(recipient):
    first = notify(recipient, "ngo_approved")
    notify(recipient, "feedback_replied")
    assert unread_count(recipient) == 2
    assert mark_read(recipient, first.pk) == 1 and unread_count(recipient) == 1
    assert mark_read(recipient) == 1 and unread_count(recipient) == 0
    delete(recipient, first.pk)
    assert Notification.objects.filter(user=recipient).count() == 1
    with pytest.raises(ValueError, match="unknown"):
        notify(recipient, "made_up")


# ---------- idempotency and audit ----------


def test_run_once_without_a_key_always_runs(recipient):
    calls = []
    run_once(recipient, None, "x", Listing, lambda: calls.append(1))  # type: ignore[arg-type, func-returns-value]
    run_once(recipient, "", "x", Listing, lambda: calls.append(1))  # type: ignore[arg-type, func-returns-value]
    assert calls == [1, 1] and not IdempotencyKey.objects.exists()


def test_audit_records_who_did_what(admin_user, make_listing):
    listing = make_listing()
    entry = audit(admin_user, "listing.check", listing, reason="spot check", when=listing.expires_at)
    assert entry.target_type == "listings.listing" and entry.target_id == str(listing.pk)
    assert entry.detail["reason"] == "spot check" and isinstance(entry.detail["when"], str)


# ---------- admin actions go through the services ----------


def admin_request(rf, user):
    request = rf.post("/")
    request.user = user
    request.session = {}
    request._messages = FallbackStorage(request)
    return request


def test_admin_actions_use_the_services_and_are_logged(rf, admin_user, make_ngo, make_listing, recipient):
    req = admin_request(rf, admin_user)
    ngo = make_ngo(status=NgoProfile.Status.PENDING)
    ngo_admin = site._registry[NgoProfile]
    ngo_admin.reject_selected(req, NgoProfile.objects.all())  # no reason written yet: refused, nothing changes
    assert NgoProfile.objects.get(user=ngo).status == NgoProfile.Status.PENDING
    ngo_admin.approve_selected(req, NgoProfile.objects.all())
    assert NgoProfile.objects.get(user=ngo).status == NgoProfile.Status.APPROVED

    listing = make_listing()
    site._registry[Listing].close_selected(req, Listing.objects.all())
    assert Listing.objects.get(pk=listing.pk).status == Listing.Status.CLOSED

    from apps.reports.services import file_report

    file_report(recipient, "listing", listing.pk, "Spam")
    site._registry[Report].mark_dismissed(req, Report.objects.all())
    assert Report.objects.get().status == Report.Status.DISMISSED

    from apps.accounts.models import User

    site._registry[User].suspend_selected(req, User.objects.filter(pk__in=[recipient.pk, admin_user.pk]))
    assert User.objects.get(pk=recipient.pk).is_suspended and not User.objects.get(pk=admin_user.pk).is_suspended
    assert set(AuditLog.objects.values_list("action", flat=True)) >= {
        "ngo.approved",
        "listing.close",
        "report.dismissed",
        "user.suspend",
    }


def test_requests_and_the_audit_log_are_read_only_in_the_admin(rf, admin_user):
    req = admin_request(rf, admin_user)
    for model in (FoodRequest, AuditLog):
        model_admin = site._registry[model]
        assert not model_admin.has_add_permission(req)
        assert not model_admin.has_change_permission(req)
        assert not model_admin.has_delete_permission(req)


@pytest.mark.parametrize("lang", ["en", "si", "ta"])
def test_every_admin_page_opens_in_every_language(client, admin_user, make_listing, recipient, make_ngo, lang):
    from allauth.mfa.models import Authenticator
    from django.urls import reverse

    Authenticator.objects.create(user=admin_user, type=Authenticator.Type.TOTP, data={"secret": "x"})
    client.force_login(admin_user)
    listing = make_listing()
    request = create_request(recipient, listing.pk, 1)
    make_ngo()
    from apps.reports.services import file_report

    file_report(recipient, "listing", listing.pk, "Looks off")
    with translation.override(lang):
        for model, model_admin in site._registry.items():
            if model._meta.app_label in {"auth", "account", "mfa", "sites"}:
                continue
            url = reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_changelist")
            assert client.get(url).status_code == 200, url
            first = model._default_manager.first()
            if first is not None and model_admin.has_view_permission(admin_request_for(admin_user), first):
                change = reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_change", args=[first.pk])
                assert client.get(change).status_code == 200, change
    assert request.pk


def admin_request_for(user):
    from django.test import RequestFactory

    req = RequestFactory().get("/")
    req.user = user
    return req
