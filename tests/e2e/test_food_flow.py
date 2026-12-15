"""A guest finds food, signs up from the listing, comes back to it, requests it and cancels; filters survive a
language switch. Runs against the Docker stack with the demo data (python manage.py seed_demo)."""

import re
import time

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.conftest import latest_code

pytestmark = pytest.mark.e2e


def first_open_listing(page: Page, base_url: str) -> str:
    page.goto(f"{base_url}/en/food/?near=kandy")
    href = page.locator(".food .stretched").first.get_attribute("href")
    assert href
    return href


def test_guest_signs_up_from_a_listing_and_requests_it(page: Page, base_url):
    listing = first_open_listing(page, base_url)
    page.goto(base_url + listing)
    stock_before = int(page.locator(".stock--big .num").inner_text())

    page.click("#request-panel a[href*='/accounts/signup/']")
    email = f"e2e-food-{int(time.time() * 1000)}@e2e.example.test"
    page.fill("#id_name", "E2E Recipient")
    page.fill("#id_email", email)
    page.fill("#id_password1", "rice-and-curry-e2e-42")
    page.fill("#id_password2", "rice-and-curry-e2e-42")
    page.check("input[name=role][value=recipient]")
    page.select_option("#id_district", label="Kandy")
    page.click("form.form button[type=submit]")
    page.wait_for_url("**/accounts/confirm-email/")
    page.fill("input[name=code]", latest_code(email))
    page.click("form.form button[type=submit]")

    page.wait_for_url(f"**{listing}")  # back on the same listing
    page.fill("#quantity", "1")
    page.click("[data-request-form] button[type=submit]")
    expect(page.locator("#request-panel .held")).to_be_visible()
    expect(page.locator(".stock--big .num")).to_have_text(str(stock_before - 1))
    expect(page.locator("#request-panel .contact")).to_have_count(0)  # no contact details before acceptance

    page.click("#request-panel form[action*='/cancel/'] summary")
    page.click("#request-panel form[action*='/cancel/'] button[name=confirm]")
    expect(page.locator("[data-request-form]")).to_be_visible()
    expect(page.locator(".stock--big .num")).to_have_text(str(stock_before))


def test_filters_update_results_and_survive_a_language_switch(page: Page, base_url):
    page.goto(f"{base_url}/en/food/?near=kandy")
    page.locator("label.chip-check", has=page.locator("input[value=bakery]")).click()
    page.wait_for_url(re.compile(r"category=bakery"))
    assert "lat=" not in page.url and "q=" not in page.url  # empty filters stay out of the address
    page.locator(".top__tools [data-lang-link][hreflang=si]").click()
    page.wait_for_url(re.compile(r"/si/food/\?.*category=bakery"))
    expect(page.locator("input[name=category][value=bakery]")).to_be_checked()
    expect(page.locator("html")).to_have_attribute("lang", "si")


def test_map_view_draws_points(page: Page, base_url):
    page.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))  # no tile traffic
    page.goto(f"{base_url}/en/food/?view=map")
    expect(page.locator(".leaflet-interactive").first).to_be_visible()
    expect(page.locator("[data-list]")).to_be_hidden()


def test_phone_menu_reaches_every_section(page: Page, base_url):
    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(f"{base_url}/en/")
    page.click(".menu--nav summary")
    page.click(".menu--nav .menu__panel a[href='/en/events/']")
    page.wait_for_url("**/en/events/")
