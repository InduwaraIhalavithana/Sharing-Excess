"""The Help button, the Help page and every page's tour: each step must point at something real, in every language."""

import json
import re
import time
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import Browser, Page, expect

from tests.e2e.conftest import BASE_URL, LANGS, THEMES, WIDTHS, latest_link, overflow_report, set_theme
from tests.e2e.test_accessibility import violations
from tests.e2e.test_signed_in import post_listing, sign_up

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("warm_fonts")]

PUBLIC = ["", "food/", "events/", "ngos/", "about/", "contact/", "help/", "privacy/", "terms/", "accounts/login/"]
SIGNED_IN = ["food/new/", "requests/", "notifications/", "settings/", "settings/privacy/", "feedback/"]
# Steps that are not always there, and that the tour skips: the report link is hidden on your own listing, and the push
# section needs VAPID keys (tests/unit/test_public_pages.py checks it appears with them).
OPTIONAL = {".report", "#push"}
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
    present = [s for s in tour["steps"] if page.locator(s["selector"]).first.is_visible()]
    for _ in present:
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


@pytest.mark.parametrize("lang", LANGS)
def test_confirming_event_emails_from_the_emailed_link(page: Page, console_errors, lang):
    """The confirm page is only reachable from the email, so its tour is checked here."""
    email = f"e2e-events-{lang}-{int(time.time() * 1000)}@e2e.example.test"
    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(f"{BASE_URL}/{lang}/events/")
    page.fill("#sub-email", email)
    page.click("main aside button[type=submit]")
    link = urlsplit(latest_link(email, "/events/confirm/"))
    page.goto(f"{BASE_URL}{link.path}?{link.query}")  # SITE_URL need not be the address the test browser uses
    run_tour(page, f"{link.path} at 390px")
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 800})
        assert overflow_report(page)["max"] <= 0, width
    for theme in THEMES:
        set_theme(page, theme)
        page.reload()
        assert violations(page) == [], theme
    page.set_viewport_size({"width": 1280, "height": 800})
    other = LANGS[(LANGS.index(lang) + 1) % len(LANGS)]
    for code in (other, lang):  # switching language keeps the link's token, so the button is still there
        page.locator(f"a[data-lang-link][hreflang={code}]:visible").first.click()
        page.wait_for_url(f"**/{code}/events/confirm/?t=*")
        expect(page.locator("main form button[type=submit]")).to_be_visible()
    page.click("main form button[type=submit]")
    page.wait_for_url(f"**/{lang}/events/")
    expect(page.locator(".toast--success")).to_be_visible()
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


def test_tours_of_pages_that_belong_to_two_people(browser: Browser):
    """Editing a listing, asking for it, the request and the other person's profile, from both sides."""
    contexts = [browser.new_context(reduced_motion="reduce") for _ in range(2)]
    donor, recipient = (c.new_page() for c in contexts)
    for p in (donor, recipient):
        p.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    try:
        sign_up(donor, "donor")
        listing = post_listing(donor)
        sign_up(recipient, "recipient")
        recipient.goto(listing)
        expect(recipient.locator(".report")).to_be_visible()  # optional for others, never for a possible recipient
        run_tour(recipient, "a listing, as a recipient")
        recipient.fill("#quantity", "2")
        recipient.click("[data-request-form] button[type=submit]")
        expect(recipient.locator("#request-panel .held")).to_be_visible()
        recipient.goto(f"{BASE_URL}/en/requests/")
        request_path = re.search(r'href="(/en/requests/\d+/)"', recipient.content()).group(1)
        profile_path = re.search(r'href="(/en/people/[^"?#]+)"', donor.content() + recipient.content())
        listing_path = listing.removeprefix(BASE_URL)[3:]
        for lang in LANGS:
            donor.goto(f"{BASE_URL}/{lang}{listing_path}edit/")
            run_tour(donor, f"edit listing in {lang}")
            for person in (donor, recipient):
                person.goto(f"{BASE_URL}/{lang}{request_path[3:]}")
                run_tour(person, f"a request in {lang}")
            if not profile_path:
                profile_path = re.search(r'href="(/\w\w/people/[^"?#]+)"', recipient.content() + donor.content())
            assert profile_path, "no link to a profile from the request page"
            recipient.goto(f"{BASE_URL}/{lang}{profile_path.group(1)[3:]}")
            run_tour(recipient, f"a profile in {lang}")
    finally:
        for c in contexts:
            c.close()
