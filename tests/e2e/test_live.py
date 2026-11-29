"""Live updates in real browsers: when a recipient requests food, the donor's dashboard shows it and a visitor
watching the listing sees the stock drop, without reloading either page."""

import re

import pytest
from playwright.sync_api import Browser, expect

from tests.e2e.conftest import BASE_URL
from tests.e2e.test_signed_in import PNG, sign_up

pytestmark = pytest.mark.e2e


def test_requests_and_stock_arrive_live(browser: Browser):
    contexts = [browser.new_context(reduced_motion="reduce") for _ in range(3)]
    donor, recipient, visitor = (c.new_page() for c in contexts)
    for p in (donor, recipient, visitor):
        p.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    try:
        sign_up(donor, "donor")
        donor.goto(f"{BASE_URL}/en/food/new/")
        donor.fill("#id_title", "E2E live bread")
        donor.fill("#id_quantity", "10")
        donor.fill("#id_area", "Kandy town")
        donor.set_input_files("#id_photos", files=[{"name": "bread.png", "mimeType": "image/png", "buffer": PNG}])
        donor.fill("#id_pickup_address", "1 Live Lane")
        donor.fill("#id_contact_phone", "0770000009")
        donor.check("#id_safety_confirmed")
        donor.click("form.form button[type=submit]")
        donor.wait_for_url(re.compile(r"/food/\d+/$"))
        listing_url = donor.url

        donor.goto(f"{BASE_URL}/en/dashboard/")
        donor.keyboard.press("Escape")
        visitor.goto(listing_url)
        expect(visitor.locator(".stock--big .num")).to_have_text("10")
        loads = [p.evaluate("performance.getEntriesByType('navigation').length") for p in (donor, visitor)]

        sign_up(recipient, "recipient")
        recipient.goto(listing_url)
        recipient.fill("#quantity", "3")
        recipient.click("[data-request-form] button[type=submit]")
        expect(recipient.locator("#request-panel .held")).to_be_visible()

        # Live, within seconds; the polling fallback would take 30-60 s.
        expect(donor.locator("#incoming")).to_contain_text("E2E live bread", timeout=8000)
        expect(donor.locator(".bell__count")).to_be_visible(timeout=8000)
        expect(visitor.locator(".stock--big .num")).to_have_text("7", timeout=8000)
        after = [p.evaluate("performance.getEntriesByType('navigation').length") for p in (donor, visitor)]
        assert after == loads  # nobody reloaded
        assert donor.url.endswith("/en/dashboard/") and visitor.url == listing_url
    finally:
        for c in contexts:
            c.close()
