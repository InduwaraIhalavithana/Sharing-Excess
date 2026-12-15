"""Audit phase 5 in a real browser: the confirm boxes (M5), the phone layout (M6) and finger-sized targets (L11)."""

import re

import pytest
from playwright.sync_api import Browser, Page, expect

from tests.e2e.conftest import BASE_URL, LANGS, overflow_report
from tests.e2e.test_signed_in import post_listing, sign_up

pytestmark = pytest.mark.e2e

PHONE = {"width": 390, "height": 844}
# Below 1100 px the filters sit on top of the results, so they fold: phone, tablets and the last folded width.
FOLDED = [390, 768, 1024, 1099]


def top_of(page: Page, selector: str) -> dict:
    box = page.locator(selector).bounding_box()
    assert box, selector
    return box


@pytest.mark.parametrize("width", FOLDED)
@pytest.mark.parametrize("lang", LANGS)
def test_small_screens_fold_the_filters_behind_one_button(page: Page, lang, width):
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(f"{BASE_URL}/{lang}/food/")
    button, near = page.locator("[data-filters-toggle]"), page.locator("#near")
    expect(page.locator("#q")).to_be_visible()
    expect(button).to_be_visible()
    expect(button).to_have_attribute("aria-expanded", "false")
    expect(near).to_be_hidden()
    assert top_of(page, "#results")["y"] < 1000, "the results start more than a screen down"
    button.click()
    expect(near).to_be_visible()
    near.select_option("kandy")
    page.wait_for_url(re.compile(r"near=kandy"))
    expect(button).to_contain_text("(1)")
    expect(near).to_be_visible()  # choosing a filter updates the results and leaves the panel open
    assert overflow_report(page)["max"] <= 0
    button.click()
    expect(near).to_be_hidden()


def test_wide_screens_and_no_javascript_keep_the_filters_open(page: Page, browser: Browser):
    for width in (1100, 1280):  # 1100 is where the filters move into their own column
        page.set_viewport_size({"width": width, "height": 800})
        page.goto(f"{BASE_URL}/en/food/")
        expect(page.locator("[data-filters-toggle]")).to_be_hidden()
        expect(page.locator("#near")).to_be_visible()

    context = browser.new_context(java_script_enabled=False, viewport=PHONE)
    try:
        plain = context.new_page()
        plain.goto(f"{BASE_URL}/en/food/")
        expect(plain.locator("[data-filters-toggle]")).to_be_hidden()
        expect(plain.locator("#near")).to_be_visible()
    finally:
        context.close()


@pytest.mark.parametrize("path", ["accounts/signup/", "accounts/login/"])
def test_the_form_comes_before_the_decorative_panel(page: Page, path):
    page.set_viewport_size(PHONE)
    page.goto(f"{BASE_URL}/en/{path}")
    assert top_of(page, ".auth__card")["y"] < top_of(page, ".auth__side")["y"]
    page.set_viewport_size({"width": 1280, "height": 800})
    side, card = top_of(page, ".auth__side"), top_of(page, ".auth__card")
    assert side["x"] + side["width"] <= card["x"] and abs(side["y"] - card["y"]) < 2  # side by side, panel left


def open_box(page: Page, form: str) -> None:
    """The first click only opens the box."""
    button = page.locator(f"{form} button[name=confirm]")
    expect(button).to_be_hidden()
    page.click(f"{form} summary")
    expect(button).to_be_visible()


def test_nothing_is_undone_without_the_second_click(browser: Browser):
    donor_ctx = browser.new_context(reduced_motion="reduce")
    recipient_ctx = browser.new_context(reduced_motion="reduce", viewport=PHONE)
    donor, recipient = donor_ctx.new_page(), recipient_ctx.new_page()
    for p in (donor, recipient):
        p.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    try:
        sign_up(donor, "donor")
        listing = post_listing(donor)
        sign_up(recipient, "recipient")

        # "Show the tour again" and "Report a problem" are big enough for a finger.
        recipient.goto(f"{BASE_URL}/en/dashboard/")
        assert top_of(recipient, ".linkish[data-tour-start]")["height"] >= 44
        recipient.goto(listing)
        assert top_of(recipient, ".report > summary")["height"] >= 44

        # HTMX: opening the box sends nothing; opening it again closes it.
        recipient.fill("#quantity", "1")
        recipient.click("[data-request-form] button[type=submit]")
        cancel = "#request-panel form[action*='/cancel/']"
        open_box(recipient, cancel)
        assert overflow_report(recipient)["max"] <= 0
        recipient.click(f"{cancel} summary")
        expect(recipient.locator(f"{cancel} button[name=confirm]")).to_be_hidden()
        open_box(recipient, cancel)
        recipient.click(f"{cancel} button[name=confirm]")
        expect(recipient.locator("[data-request-form]")).to_be_visible()

        # Enter in the reason box must not get past the confirm box.
        edit = listing + "edit/"
        close = "form[action$='/close/']"
        donor.goto(edit)
        sent = []
        donor.on("request", lambda r: sent.append(r.url) if r.method == "POST" and "/close/" in r.url else None)
        donor.fill("#close-reason", "All gone")
        donor.press("#close-reason", "Enter")
        donor.wait_for_timeout(1000)
        assert sent == [], "Enter in the reason box sent the close form"
        expect(donor.locator(".toast")).to_have_count(0)
        donor.goto(edit)
        expect(donor.locator(close)).to_be_visible()
        expect(donor.locator(".toast")).to_have_count(0)

        # Without JavaScript the box still works, and the listing closes.
        plain_ctx = browser.new_context(java_script_enabled=False, storage_state=donor_ctx.storage_state())
        try:
            plain = plain_ctx.new_page()
            plain.goto(edit)
            open_box(plain, close)
            plain.fill("#close-reason", "All gone")
            plain.click(f"{close} button[name=confirm]")
            plain.wait_for_url(re.compile(r"/dashboard/"))
            expect(plain.locator(".toast")).to_contain_text("Listing closed")
        finally:
            plain_ctx.close()

        # The ✕ on a notification is named, and asks first.
        donor.goto(f"{BASE_URL}/en/notifications/")
        notes = donor.locator(".note")
        expect(notes.first).to_be_visible()
        before = notes.count()
        first = notes.first.locator("details.confirm")
        expect(first.locator("summary")).to_have_attribute("aria-label", "Delete")
        first.locator("summary").click()
        expect(notes).to_have_count(before)
        first.locator("button[name=confirm]").click()
        expect(notes).to_have_count(before - 1)
    finally:
        donor_ctx.close()
        recipient_ctx.close()
