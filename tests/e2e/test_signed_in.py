"""Signed-in journeys with two real people in two browser windows, and every signed-in page at every width."""

import re
import struct
import time
import zlib

import pytest
from playwright.sync_api import Browser, Page, expect

from tests.e2e.conftest import BASE_URL, LANGS, LOCAL_URL, WIDTHS, horizontal_overflow, latest_code

pytestmark = pytest.mark.e2e


def _png(width: int = 64, height: int = 48) -> bytes:
    """A small valid PNG built with the standard library, so the upload goes through the real photo pipeline."""

    def chunk(kind: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(kind + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", crc)

    signature = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
    rows = b"".join(bytes([0]) + bytes([200, 140, 60]) * width for _ in range(height))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return signature + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


PNG = _png()


def sign_up(page: Page, role: str, lang: str = "en", base: str = BASE_URL) -> str:
    email = f"e2e-{role}-{int(time.time() * 1000)}@e2e.example.test"
    page.goto(f"{base}/{lang}/accounts/signup/")
    page.fill("#id_name", f"E2E {role.title()}")
    page.fill("#id_email", email)
    page.fill("#id_password1", "rice-and-curry-e2e-42")
    page.fill("#id_password2", "rice-and-curry-e2e-42")
    page.check(f"input[name=role][value={role}]")
    page.select_option("#id_district", index=11)  # Kandy, in every language's order
    page.click("form.form button[type=submit]")
    page.wait_for_url("**/accounts/confirm-email/")
    page.fill("input[name=code]", latest_code(email))
    page.click("form.form button[type=submit]")
    page.wait_for_url(re.compile(r"/dashboard/"))
    page.keyboard.press("Escape")  # close the first-run tour
    return email


def post_listing(donor: Page) -> str:
    donor.click(".share-card")
    donor.fill("#id_title", "E2E rice and curry")
    donor.fill("#id_quantity", "6")
    donor.fill("#id_area", "Peradeniya")
    donor.set_input_files("#id_photos", files=[{"name": "food.png", "mimeType": "image/png", "buffer": PNG}])
    donor.locator("[data-pickup-map]").click(position={"x": 120, "y": 120})
    assert donor.input_value("[name=pickup_lat]")
    donor.fill("#id_pickup_address", "12 E2E Road")
    donor.fill("#id_contact_phone", "0771112222")
    donor.check("#id_safety_confirmed")
    donor.click("form.form button[type=submit]")
    donor.wait_for_url(re.compile(r"/food/\d+/$"))
    return donor.url


def test_donor_posts_food_and_a_recipient_gets_it(browser: Browser):
    donor_ctx = browser.new_context(reduced_motion="reduce")
    recipient_ctx = browser.new_context(reduced_motion="reduce")
    donor, recipient = donor_ctx.new_page(), recipient_ctx.new_page()
    for p in (donor, recipient):
        p.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    try:
        sign_up(donor, "donor")
        listing_url = post_listing(donor)
        expect(donor.locator(".gallery img")).to_have_count(1)

        sign_up(recipient, "recipient")
        recipient.goto(listing_url)
        recipient.fill("#quantity", "2")
        recipient.click("[data-request-form] button[type=submit]")
        expect(recipient.locator("#request-panel .held")).to_be_visible()

        donor.goto(f"{BASE_URL}/en/dashboard/")
        expect(donor.locator("#incoming")).to_contain_text("E2E rice and curry")
        expect(donor.locator(".bell__count")).to_be_visible()
        donor.locator("#incoming form button[type=submit]").first.click()
        expect(donor.locator(".req-list")).to_contain_text("E2E rice and curry")

        recipient.goto(listing_url)
        expect(recipient.locator("#request-panel .contact")).to_contain_text("0771112222")
        expect(recipient.locator("#request-panel .contact")).to_contain_text("12 E2E Road")
    finally:
        donor_ctx.close()
        recipient_ctx.close()


def test_only_pressing_use_my_location_records_consent(browser: Browser):
    # "localhost" is a secure context, which the browser needs before it gives a location.
    context = browser.new_context(
        reduced_motion="reduce", geolocation={"latitude": 7.29, "longitude": 80.63}, permissions=["geolocation"]
    )
    page = context.new_page()

    def location_choice() -> str:
        page.goto(f"{LOCAL_URL}/en/settings/privacy/")
        return page.locator("li.consent-row").filter(has_text="Using my location").inner_text()

    try:
        sign_up(page, "recipient", base=LOCAL_URL)
        page.goto(f"{LOCAL_URL}/en/food/?lat=7.29&lng=80.63")  # a link someone sent
        assert "Not asked yet" in location_choice()
        page.goto(f"{LOCAL_URL}/en/food/")
        page.click("[data-geo-button]")
        page.wait_for_url(re.compile(r"lat=7\.290"))
        assert "Not asked yet" not in location_choice()
    finally:
        context.close()


SIGNED_IN_PAGES = [
    "/{lang}/dashboard/",
    "/{lang}/requests/",
    "/{lang}/notifications/",
    "/{lang}/settings/",
    "/{lang}/settings/privacy/",
    "/{lang}/feedback/",
]


@pytest.mark.parametrize("role", ["donor", "recipient"])
def test_signed_in_pages_fit_every_width_in_every_language(page: Page, console_errors, role):
    page.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    sign_up(page, role)
    pages = SIGNED_IN_PAGES + (["/{lang}/food/new/"] if role == "donor" else [])
    for lang in LANGS:
        for path in pages:
            url = BASE_URL + path.format(lang=lang)
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 900})
                page.goto(url)
                assert page.locator("html").get_attribute("lang") == lang
                assert horizontal_overflow(page) <= 0, f"{url} scrolls sideways at {width}px"
    assert console_errors == [], "\n".join(console_errors)


def test_the_tour_runs_once_and_can_be_shown_again(page: Page):
    page.goto(f"{BASE_URL}/en/")
    sign_up_page = page
    email = f"e2e-tour-{int(time.time() * 1000)}@e2e.example.test"
    sign_up_page.goto(f"{BASE_URL}/en/accounts/signup/")
    sign_up_page.fill("#id_name", "E2E Tour")
    sign_up_page.fill("#id_email", email)
    sign_up_page.fill("#id_password1", "rice-and-curry-e2e-42")
    sign_up_page.fill("#id_password2", "rice-and-curry-e2e-42")
    sign_up_page.check("input[name=role][value=donor]")
    sign_up_page.select_option("#id_district", index=11)
    sign_up_page.click("form.form button[type=submit]")
    sign_up_page.fill("input[name=code]", latest_code(email))
    sign_up_page.click("form.form button[type=submit]")
    page.wait_for_url(re.compile(r"/dashboard/"))
    box = page.locator(".tour-box")
    expect(box).to_be_visible()
    while box.locator("button.btn--leaf").count():
        last = box.locator("button.btn--leaf").inner_text() == "Done"
        box.locator("button.btn--leaf").click()
        if last:
            break
    expect(box).to_have_count(0)
    page.reload()
    expect(page.locator(".tour-box")).to_have_count(0)  # once is enough
    page.click("[data-tour-start]")
    expect(page.locator(".tour-box")).to_be_visible()
