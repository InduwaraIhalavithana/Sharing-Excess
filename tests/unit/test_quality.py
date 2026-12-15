"""Phase 7: low-data mode, the installable app (manifest, service worker, offline page) and page weight."""

import contextlib
import json

import pytest

pytestmark = pytest.mark.django_db


def test_low_data_mode_is_a_per_device_switch(client):
    response = client.post("/low-data/", {"low_data": "on", "next": "/en/food/"})
    assert response.status_code == 302 and response["Location"] == "/en/food/"
    assert response.cookies["low_data"].value == "1" and response.cookies["low_data"]["httponly"]
    page = client.get("/en/").content.decode()
    assert "data-low-data" in page and "Low-data mode: on" in page
    client.post("/low-data/", {"low_data": "off"})
    assert "data-low-data" not in client.get("/en/").content.decode()


def test_low_data_mode_never_redirects_elsewhere(client):
    response = client.post("/low-data/", {"low_data": "on", "next": "https://evil.example/"})
    assert response["Location"] == "/"


def test_low_data_lists_show_no_photos_and_details_wait_for_a_tap(client, make_listing):
    from tests.unit.conftest import photo

    listing = make_listing()
    from apps.listings.services import add_image

    add_image(listing.donor, listing.pk, photo())
    normal = client.get("/en/food/").content.decode()
    assert '<img src="/media/' in normal
    client.cookies["low_data"] = "1"
    listed = client.get("/en/food/").content.decode()
    assert '<img src="/media/' not in listed and "food__icon" in listed and f"#i-{listing.icon_name}" in listed
    detail = client.get(f"/en/food/{listing.pk}/").content.decode()
    assert 'data-src="/media/' in detail and "data-show-photos" in detail and '<img src="/media/' not in detail


def test_low_data_skips_web_font_downloads(client):
    assert "noto-sans-latin" in client.get("/en/").content.decode()
    client.cookies["low_data"] = "1"
    assert 'rel="preload"' not in client.get("/en/").content.decode()


def test_pages_preload_only_their_own_fonts(client):
    for lang in ("en", "si", "ta"):
        page = client.get(f"/{lang}/").content.decode()
        assert "noto-sans-sinhala" not in page and "noto-sans-tamil" not in page  # loaded by CSS only when needed


def test_maps_load_their_library_only_when_drawn(client):
    page = client.get("/en/food/?view=map").content.decode()
    assert "data-leaflet-js=" in page
    assert '<script src="/static/js/vendor/leaflet' not in client.get("/en/food/").content.decode()


def test_web_app_manifest(client):
    response = client.get("/manifest.webmanifest")
    assert response["Content-Type"] == "application/manifest+json"
    data = json.loads(response.content)
    assert data["display"] == "standalone" and data["start_url"].startswith("/")
    assert {i["sizes"] for i in data["icons"]} >= {"192x192", "512x512"}
    assert any(i.get("purpose") == "maskable" for i in data["icons"])
    assert 'rel="manifest"' in client.get("/en/").content.decode()


@pytest.mark.parametrize("lang", ["en", "si", "ta"])
def test_offline_page_is_standalone_and_translated(client, lang, recipient):
    client.force_login(recipient)
    page = client.get(f"/{lang}/offline/").content.decode()
    assert f'<html lang="{lang}">' in page
    assert recipient.email not in page and recipient.name not in page  # nothing personal is cached on the device
    assert "ws-connect" not in page


def test_service_worker_caches_only_static_files_and_offline_pages(client, settings):
    sw = client.get("/sw.js").content.decode()
    assert '"/en/offline/"' in sw and '"/si/offline/"' in sw and '"/ta/offline/"' in sw
    assert 'credentials: "omit"' in sw  # the cached offline page is the signed-out one
    assert 'url.pathname.startsWith("/static/")' in sw
    assert "/media/" not in sw  # photos are not stored on the device
    assert "const CACHE_STATIC = true;" in sw  # production: fingerprinted files, safe to keep
    settings.DEBUG = True
    assert "const CACHE_STATIC = false;" in client.get("/sw.js").content.decode()  # development: never hide edits


def test_service_worker_cache_name_changes_with_the_files(client, settings):
    first = client.get("/sw.js").content.decode().split('const CACHE = "', 1)[1].split('"', 1)[0]
    settings.STATIC_URL = "/static-v2/"
    second = client.get("/sw.js").content.decode().split('const CACHE = "', 1)[1].split('"', 1)[0]
    assert first != second


def test_load_test_data_is_debug_only_and_adds_up(settings, tmp_path, kandy, make_user):
    from django.core.management import CommandError, call_command

    from apps.core.errors import DomainError
    from apps.requests.services import create_request

    path = str(tmp_path / "load.json")
    with pytest.raises(CommandError):
        call_command("loadtest", "--setup", path)  # never on a production-like stack
    settings.DEBUG = True
    call_command("loadtest", "--setup", path)
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    assert len(data["sessions"]) == 50 and data["portions"] == 10
    from apps.accounts.models import User

    for user in User.objects.filter(email__startswith="load-", role="recipient")[:12]:
        with contextlib.suppress(DomainError):  # the 11th and 12th find nothing left
            create_request(user, data["listing"], 1)
    call_command("loadtest", "--check", path)
    call_command("loadtest", "--clear")
    assert not User.objects.filter(email__startswith="load-").exists()


def test_cached_food_cards_follow_every_stock_change(
    client, make_listing, recipient, settings, django_capture_on_commit_callbacks
):
    import re

    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    from apps.listings.feed_cache import feed_version
    from apps.requests.services import create_request

    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

    def stock() -> list[str]:
        return re.findall(r'class="num">([0-9.]+)</b>', client.get("/en/food/").content.decode())

    with django_capture_on_commit_callbacks(execute=True):
        listing = make_listing(quantity="5")
    assert stock() == ["5"]
    with CaptureQueriesContext(connection) as again:
        assert stock() == ["5"]
    before = feed_version()
    with django_capture_on_commit_callbacks(execute=True):
        create_request(recipient, listing.pk, 2)  # the hold bumps the version
    assert feed_version() > before
    assert stock() == ["3"]
    with CaptureQueriesContext(connection) as fresh:
        stock()
    assert len(again.captured_queries) < len(fresh.captured_queries) or len(again.captured_queries) <= 6
