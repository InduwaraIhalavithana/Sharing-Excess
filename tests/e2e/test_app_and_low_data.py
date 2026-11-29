"""The installable app works offline, and low-data mode keeps photos, maps and web fonts off the wire until asked."""

import re

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.conftest import BASE_URL, LANGS, LOCAL_URL

pytestmark = pytest.mark.e2e

OFFLINE_HEADING = {"en": "No connection", "si": "සම්බන්ධතාවක් නැත", "ta": "இணைப்பு இல்லை"}


@pytest.mark.parametrize("lang", LANGS)
def test_without_signal_the_offline_page_appears_in_your_language(page: Page, lang):
    page.goto(f"{LOCAL_URL}/{lang}/")
    page.evaluate("async () => { await navigator.serviceWorker.ready; }")
    page.reload()  # the worker now controls the page
    page.context.set_offline(True)
    try:
        page.goto(f"{LOCAL_URL}/{lang}/food/")
        expect(page.get_by_role("heading", level=1)).to_have_text(OFFLINE_HEADING[lang])
    finally:
        page.context.set_offline(False)


def test_the_app_can_be_installed(page: Page):
    page.goto(f"{BASE_URL}/en/")
    href = page.locator("link[rel=manifest]").get_attribute("href")
    manifest = page.request.get(BASE_URL + href).json()
    assert manifest["display"] == "standalone"
    for icon in manifest["icons"]:
        assert page.request.get(BASE_URL + icon["src"]).ok, icon["src"]


def _requests(page: Page) -> list[str]:
    seen: list[str] = []
    page.on("request", lambda r: seen.append(r.url))
    return seen


def test_low_data_mode_loads_maps_and_fonts_only_when_asked(page: Page, console_errors):
    tiles = []
    page.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: (tiles.append(1), route.fulfill(status=204)))
    page.context.add_cookies([{"name": "low_data", "value": "1", "url": BASE_URL}])
    seen = _requests(page)
    page.goto(f"{BASE_URL}/en/food/?view=map")
    page.wait_for_load_state("networkidle")
    assert not [u for u in seen if "/fonts/" in u], "low-data mode uses the phone's own fonts"
    assert not [u for u in seen if "leaflet" in u] and not tiles, "the map waits for a tap"
    page.get_by_role("button", name="Load the map (uses data)").click()
    expect(page.locator(".leaflet-container")).to_be_visible()
    assert [u for u in seen if "leaflet" in u]
    assert console_errors == [], "\n".join(console_errors)


def test_low_data_mode_switch_in_the_footer(page: Page):
    page.goto(f"{BASE_URL}/en/events/")
    page.get_by_role("button", name="Low-data mode: off").click()
    expect(page).to_have_url(re.compile(r"/en/events/$"))
    assert page.locator("html").get_attribute("data-low-data") is not None
    page.get_by_role("button", name="Low-data mode: on").click()
    assert page.locator("html").get_attribute("data-low-data") is None


def test_maps_still_draw_normally(page: Page, console_errors):
    page.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    page.goto(f"{BASE_URL}/en/food/?view=map")
    expect(page.locator(".leaflet-container")).to_be_visible()
    expect(page.locator(".leaflet-interactive").first).to_be_attached()
    assert console_errors == [], "\n".join(console_errors)
