import re

import pytest
from django.core import mail
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.accounts.models import User
from apps.organisations.models import NgoProfile

pytestmark = pytest.mark.django_db


def signup(client, kandy, lang="en", **overrides):
    data = {
        "name": "Nimali Perera",
        "email": "nimali@example.com",
        "password1": "rice-and-curry-42",
        "password2": "rice-and-curry-42",
        "role": "recipient",
        "district": kandy.pk,
        "org_name": "",
    }
    data.update(overrides)
    return client.post(f"/{lang}/accounts/signup/", data)


def emailed_code() -> str:
    return re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)


def test_sign_up_needs_the_emailed_code(client, kandy):
    response = signup(client, kandy)
    assert response.status_code == 302
    assert response["Location"].endswith("/accounts/confirm-email/")
    user = User.objects.get(email="nimali@example.com")
    assert user.name == "Nimali Perera" and user.role == "recipient" and user.district == kandy
    assert not user.emailaddress_set.get().verified

    response = client.post("/en/accounts/confirm-email/", {"code": emailed_code()})
    assert response.status_code == 302
    assert user.emailaddress_set.get().verified
    assert client.get("/en/").context["user"].is_authenticated  # signed in after confirming


def test_wrong_code_is_rejected(client, kandy):
    signup(client, kandy)
    response = client.post("/en/accounts/confirm-email/", {"code": "ZZZZZZ"})
    assert response.status_code == 200
    assert not User.objects.get(email="nimali@example.com").emailaddress_set.get().verified


def test_ngo_sign_up_needs_an_organisation_name_and_waits_for_approval(client, kandy):
    response = signup(client, kandy, role="ngo", email="kitchen@example.com")
    assert response.status_code == 200
    assert "org_name" in response.context["form"].errors

    signup(client, kandy, role="ngo", email="kitchen@example.com", org_name="Hill Country Community Kitchen")
    profile = NgoProfile.objects.get(user__email="kitchen@example.com")
    assert profile.org_name == "Hill Country Community Kitchen"
    assert profile.status == NgoProfile.Status.PENDING


@pytest.mark.parametrize("role", ["admin", "superuser", ""])
def test_sign_up_cannot_choose_admin(client, kandy, role):
    response = signup(client, kandy, role=role, is_staff="on", is_superuser="on")
    assert response.status_code == 200
    assert not User.objects.filter(email="nimali@example.com").exists()


def test_signed_up_users_are_never_staff(client, kandy):
    signup(client, kandy, is_staff="on", is_superuser="on")
    user = User.objects.get(email="nimali@example.com")
    assert not user.is_staff and not user.is_superuser


def test_sign_in_with_password(client, make_user):
    make_user(email="donor@example.com")
    response = client.post("/en/accounts/login/", {"login": "donor@example.com", "password": "throwaway-pass-123"})
    assert response.status_code == 302


def test_changing_the_password_signs_out_other_sessions(client, make_user, django_user_model):
    from django.test import Client

    make_user(email="donor@example.com")
    other = Client()
    other.login(email="donor@example.com", password="throwaway-pass-123")
    client.login(email="donor@example.com", password="throwaway-pass-123")

    response = client.post(
        "/en/accounts/password/change/",
        {"oldpassword": "throwaway-pass-123", "password1": "a-new-pass-for-kandy", "password2": "a-new-pass-for-kandy"},
    )
    assert response.status_code == 302
    assert client.get("/en/").context["user"].is_authenticated
    assert not other.get("/en/").context["user"].is_authenticated


def test_admin_panel_opens_without_a_second_step(client, make_user):
    admin = make_user(email="admin@example.com", role=User.Role.ADMIN, is_staff=True, is_superuser=True)
    client.force_login(admin)
    assert client.get("/en/admin/").status_code == 200


def test_create_admin_reads_env_and_never_prints_the_password(monkeypatch, capsys, settings):
    settings.ADMIN_EMAIL = "Admin@SharingExcess.lk"
    secret = "a-long-throwaway-admin-pass"
    monkeypatch.setenv("ADMIN_PASSWORD", secret)
    call_command("create_admin")
    out = capsys.readouterr().out
    assert secret not in out
    admin = User.objects.get(email="admin@sharingexcess.lk")
    assert admin.is_admin and admin.is_staff and admin.is_superuser and admin.check_password(secret)
    assert admin.emailaddress_set.get().verified

    monkeypatch.setenv("ADMIN_PASSWORD", "short")
    with pytest.raises(CommandError):
        call_command("create_admin")


def test_create_admin_keeps_one_admin_and_reports_it(monkeypatch, capsys, settings, make_user):
    with pytest.raises(CommandError, match="no admin"):
        call_command("create_admin", exists=True)
    make_user(email="first-admin@example.com", role=User.Role.ADMIN, is_staff=True, is_superuser=True)
    call_command("create_admin", exists=True)
    assert "first-admin@example.com" in capsys.readouterr().out

    settings.ADMIN_EMAIL = "second-admin@example.com"
    monkeypatch.setenv("ADMIN_PASSWORD", "a-long-throwaway-admin-pass")
    with pytest.raises(CommandError, match="one admin account"):
        call_command("create_admin")
    assert User.objects.filter(role=User.Role.ADMIN).count() == 1


def test_the_admin_account_cannot_be_deleted_from_the_panel(rf, make_user):
    from django.contrib.admin.sites import site

    admin = make_user(email="admin@example.com", role=User.Role.ADMIN, is_staff=True, is_superuser=True)
    donor = make_user(email="donor@example.com")
    request = rf.get("/")
    request.user = admin
    model_admin = site._registry[User]
    assert not model_admin.has_delete_permission(request, admin)
    assert model_admin.has_delete_permission(request, donor)


def test_names_come_from_the_single_name_field(make_user):
    user = make_user(email="names@e2e.example.test", name="Nimal Perera")
    assert user.get_full_name() == "Nimal Perera"
    assert user.get_short_name() == "Nimal"


GREETING = {
    "en": "Hello from Sharing Excess!",
    "si": "Sharing Excess වෙතින් ආයුබෝවන්!",
    "ta": "Sharing Excess இலிருந்து வணக்கம்!",
}
THANKS = {
    "en": "Thank you for using Sharing Excess!",
    "si": "Sharing Excess භාවිත කිරීම ගැන ස්තූතියි!",
    "ta": "Sharing Excess ஐப் பயன்படுத்தியதற்கு நன்றி!",
}


@pytest.mark.parametrize("lang", ["en", "si", "ta"])
def test_sign_up_emails_name_the_site(client, kandy, settings, lang):
    settings.SITE_URL = "https://share.example.lk"
    signup(client, kandy, lang=lang)
    body = mail.outbox[-1].body
    assert GREETING[lang] in body and THANKS[lang] in body
    assert "share.example.lk" in body and "example.com" not in body.replace("nimali@example.com", "")


def test_the_already_registered_email_says_which_address(client, kandy, make_user):
    make_user(email="nimali@example.com")
    signup(client, kandy)
    assert "nimali@example.com" in mail.outbox[-1].body
