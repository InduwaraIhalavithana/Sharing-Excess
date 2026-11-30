"""README and docs screenshots of the running site with demo data. Not part of the normal browser run.

    docker compose exec web python manage.py seed_demo
    docker compose exec web python manage.py demo_sessions /app/.screenshot-sessions.json
    $env:E2E_ARGS = "-m screenshots"; docker compose --profile e2e run --rm e2e; Remove-Item Env:E2E_ARGS

Writes docs/screenshots/*.jpg. Demo accounts only; the sessions file is deleted afterwards.
"""

import json
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page

from tests.e2e.conftest import BASE_URL

pytestmark = pytest.mark.screenshots

OUT = Path("docs/screenshots")
SESSIONS = Path(".screenshot-sessions.json")
DESKTOP = {"width": 1440, "height": 900}
PHONE = {"width": 390, "height": 844}


def context(browser: Browser, theme: str, viewport: dict, role: str | None = None):
    ctx = browser.new_context(viewport=viewport, reduced_motion="reduce", locale="en-GB", device_scale_factor=1)
    cookies = [{"name": "theme", "value": theme, "url": BASE_URL}]
    if role:
        cookies.append({"name": "sessionid", "value": json.loads(SESSIONS.read_text())[role], "url": BASE_URL})
    ctx.add_cookies(cookies)
    return ctx


def shot(page: Page, name: str, url: str, scroll_to: str | None = None) -> None:
    page.goto(f"{BASE_URL}{url}")
    page.wait_for_load_state("networkidle")
    page.keyboard.press("Escape")  # a first-run tour, if any
    page.evaluate("window.scrollTo(0, 0)")
    if scroll_to:
        page.locator(scroll_to).first.scroll_into_view_if_needed()
        page.evaluate("window.scrollBy(0, -110)")
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / f"{name}.jpg"), type="jpeg", quality=82)


SHOTS = [  # name, url, theme, viewport, role, scroll_to
    ("01-home", "/en/", "light", DESKTOP, None, None),
    ("02-home-dark", "/en/", "dark", DESKTOP, None, None),
    ("03-map", "/en/", "light", DESKTOP, None, ".mapbox"),
    ("04-what-people-share", "/en/", "dark", DESKTOP, None, ".tiles"),
    ("05-find", "/en/food/", "light", DESKTOP, None, "#results"),
    ("06-essentials", "/en/food/?kind=essentials", "dark", DESKTOP, None, "#results"),
    ("07-donor-dashboard", "/en/dashboard/", "light", DESKTOP, "donor", None),
    ("08-recipient-dashboard", "/en/dashboard/", "dark", DESKTOP, "recipient", None),
    ("09-ngo-dashboard", "/en/dashboard/", "light", DESKTOP, "ngo", None),
    ("10-events", "/en/events/", "light", DESKTOP, None, None),
    ("11-about", "/en/about/", "light", DESKTOP, None, ".creator"),
    ("12-sinhala", "/si/", "dark", DESKTOP, None, None),
    ("13-phone", "/en/", "light", PHONE, None, None),
    ("14-phone-find-dark", "/ta/food/", "dark", PHONE, None, ".food"),
]


@pytest.mark.parametrize(("name", "url", "theme", "viewport", "role", "scroll_to"), SHOTS, ids=[s[0] for s in SHOTS])
def test_screenshot(browser: Browser, name, url, theme, viewport, role, scroll_to):
    if role and not SESSIONS.exists():
        pytest.skip("run manage.py demo_sessions first")
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = context(browser, theme, viewport, role)
    try:
        page = ctx.new_page()
        page.route("**/*tile.openstreetmap.org/**", lambda route: route.fulfill(status=204))
        shot(page, name, url, scroll_to)
    finally:
        ctx.close()


def test_listing_screenshot(browser: Browser):
    ctx = context(browser, "light", DESKTOP)
    try:
        page = ctx.new_page()
        page.goto(f"{BASE_URL}/en/food/")
        href = page.locator(".food .stretched").first.get_attribute("href")
        shot(page, "15-listing", href)
    finally:
        ctx.close()
