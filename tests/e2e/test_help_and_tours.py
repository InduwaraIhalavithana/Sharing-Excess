"""The Help button, the Help page and every page's tour: each step must point at something real, in every language."""

import json
import re

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.conftest import BASE_URL, LANGS, overflow_report
from tests.e2e.test_signed_in import sign_up

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("warm_fonts")]

PUBLIC = ["", "food/", "events/", "ngos/", "about/", "contact/", "help/", "privacy/", "terms/", "accounts/login/"]
SIGNED_IN = ["food/new/", "requests/", "notifications/", "settings/", "settings/privacy/", "feedback/"]
# Steps that are only there for some visitors (the report link is hidden on your own listing).
OPTIONAL = {".report"}
COVERED_JS = """() => {
  const h = document.querySelector('.help-button').getBoundingClientRect();
  return [...document.querySelectorAll('.foot a, .foot button')].filter((e) => {
    const r = e.getBoundingClientRect();
    return r.width && r.left < h.right && r.right > h.left && r.top < h.bottom && r.bottom > h.top;
  }).length;
}"""


def run_tour(page: Page, where: str) -> None:
    tour = json.loads(page.locator("#tour-steps").inner_text() or page.locator("#tour-steps").text_content())
    assert tour["steps"], where
    missing = [
        s["selector"]
        for s in tour["steps"]
        if s["selector"] not in OPTIONAL and not page.locator(s["selector"]).first.is_visible()
    ]
    assert not missing, f"{where}: tour steps point at nothing: {missing}"
    page.click(".help-button")
    page.click(".help [data-tour-start]")
    box = page.locator(".tour-box")
    for _ in range(len(tour["steps"])):
        expect(box).to_be_visible()
        report = overflow_report(page)
        assert report["max"] <= 0, f"{where}: something sticks out during the tour: {report['offenders']}"
        box.locator("button.btn--leaf").click()
    expect(box).to_have_count(0)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", [390, 1280])
def test_every_public_page_has_a_tour_that_works(page: Page, console_errors, lang, width):
    page.set_viewport_size({"width": width, "height": 800})
    for path in PUBLIC:
        page.goto(f"{BASE_URL}/{lang}/{path}")
        expect(page.locator(".tour-box")).to_have_count(0)  # page tours never start by themselves
        run_tour(page, f"/{lang}/{path} at {width}px")
    for listing in ("food/", "events/", "ngos/"):
        page.goto(f"{BASE_URL}/{lang}/{listing}")
        href = page.locator(".stretched").first.get_attribute("href")
        page.goto(BASE_URL + href)
        run_tour(page, f"{href} at {width}px")
    assert console_errors == [], "\n".join(console_errors)


@pytest.mark.parametrize("lang", LANGS)
def test_every_signed_in_page_has_a_tour_that_works(page: Page, console_errors, lang):
    page.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    sign_up(page, "donor")
    for path in SIGNED_IN:
        page.goto(f"{BASE_URL}/{lang}/{path}")
        run_tour(page, f"/{lang}/{path}")
    assert console_errors == [], "\n".join(console_errors)


@pytest.mark.parametrize("width", [390, 1280])
def test_help_page_answers_and_starts_tours(page: Page, width):
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(f"{BASE_URL}/en/")
    page.click(".help-button")
    page.click(".help a[href$='/help/']")
    expect(page.get_by_role("heading", level=1)).to_have_text("Help and support")
    first = page.locator(".faq details").first
    first.locator("summary").click()
    expect(first.locator("p")).to_be_visible()
    page.locator(".help-tours a[href*='/food/']").first.click()
    expect(page.locator(".tour-box")).to_be_visible()  # ?tour=1 starts the tour on the page you picked


def test_help_button_covers_no_footer_link_at_the_end_of_the_page(page: Page):
    for width in (360, 390, 768, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        page.goto(f"{BASE_URL}/en/")
        page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        covered = page.evaluate(COVERED_JS)
        assert covered == 0, f"the Help button covers a footer link at {width}px"
