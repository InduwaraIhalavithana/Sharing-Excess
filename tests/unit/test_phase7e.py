"""Audit phase 7e: the unsubscribe link only asks (A2-M2), the looser admin CSP is for the admin only (A2-L2), and the
data page says the password is asked again (A2-L5)."""

import pytest
from django.core import signing

from apps.core.middleware import is_admin_path
from apps.events.models import EventSubscriber

pytestmark = pytest.mark.django_db
ADDRESS = "fan@example.com"


def link(salt="event-unsubscribe") -> str:
    return f"/en/events/unsubscribe/?t={signing.dumps(ADDRESS, salt=salt)}"


@pytest.fixture
def subscriber():
    return EventSubscriber.objects.create(email=ADDRESS)


@pytest.mark.parametrize("method", ["get", "head"])
def test_opening_the_unsubscribe_link_removes_nobody(client, subscriber, method):
    """A mail scanner or link preview opens links; it must not unsubscribe anyone (A2-M2)."""
    assert getattr(client, method)(link()).status_code == 200
    assert EventSubscriber.objects.filter(email=ADDRESS).exists()


@pytest.mark.parametrize("lang", ["en", "si", "ta"])
def test_the_page_shows_the_address_and_a_button(client, subscriber, lang):
    page = client.get(link().replace("/en/", f"/{lang}/")).content.decode()
    assert ADDRESS in page and 'method="post"' in page and "csrfmiddlewaretoken" in page


def test_pressing_the_button_removes_the_subscriber(client, subscriber):
    response = client.post(link())
    assert response.status_code == 302
    assert not EventSubscriber.objects.exists()


def test_a_bad_or_foreign_token_does_nothing_on_get_or_post(client, subscriber):
    for url in ("/en/events/unsubscribe/?t=forged", "/en/events/unsubscribe/", link("event-subscribe-confirm")):
        assert client.get(url).status_code == 404
        assert client.post(url).status_code == 404
    assert EventSubscriber.objects.exists()


@pytest.mark.parametrize(
    ("path", "admin"),
    [
        ("/en/admin/", True),
        ("/si/admin/accounts/user/", True),
        ("/ta/admin/login/", True),
        ("/admin/", True),
        ("/en/x/admin/", False),
        ("/en/events/admin/", False),
        ("/en/administrator/", False),
        ("/xx/admin/", False),
        ("/en/", False),
        ("/", False),
    ],
)
def test_only_the_admin_prefix_gets_the_loose_policy(path, admin):
    assert is_admin_path(path) is admin


def test_a_public_path_containing_admin_gets_the_strict_csp(client, make_user):
    """A2-L2: the header, not only the helper."""
    assert "unsafe" not in client.get("/en/x/admin/")["Content-Security-Policy"]
    client.force_login(make_user(email="staff@example.com", is_staff=True))
    assert "unsafe-eval" in client.get("/en/admin/password_change/")["Content-Security-Policy"]


@pytest.mark.parametrize("lang", ["en", "si", "ta"])
def test_the_data_page_says_the_password_is_asked_again(client, donor, lang):
    client.force_login(donor)
    page = client.get(f"/{lang}/settings/privacy/").content.decode()
    assert ("password once more" in page) == (lang == "en")  # si and ta show their own words
