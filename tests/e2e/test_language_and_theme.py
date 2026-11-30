import pytest
from playwright.sync_api import Page, expect

from tests.e2e.conftest import set_theme

pytestmark = pytest.mark.e2e


def test_language_switch_keeps_query_typed_text_choices_and_theme(page: Page, base_url):
    set_theme(page, "dark")
    page.set_viewport_size({"width": 1280, "height": 700})
    page.goto(f"{base_url}/en/accounts/signup/?from=e2e")
    page.fill("#id_name", "Nimali Perera")
    page.fill("#id_email", "nimali@example.test")
    page.fill("#id_password1", "never-carried-over")
    page.check("input[name=role][value=donor]")
    page.mouse.wheel(0, 400)
    page.wait_for_timeout(200)

    page.click(".top__tools a[data-lang-link][hreflang=si]")
    page.wait_for_url("**/si/accounts/signup/?from=e2e")

    expect(page.locator("#id_name")).to_have_value("Nimali Perera")
    expect(page.locator("#id_email")).to_have_value("nimali@example.test")
    expect(page.locator("#id_password1")).to_have_value("")  # passwords are never stored
    expect(page.locator("input[name=role][value=donor]")).to_be_checked()
    assert page.locator("html").get_attribute("data-theme") == "dark"
    assert page.evaluate("window.scrollY") > 100


def test_theme_switch_applies_at_once_and_is_remembered(page: Page, base_url):
    page.goto(f"{base_url}/en/")
    page.click(".top__tools button[name=theme][value=dark]")
    assert page.locator("html").get_attribute("data-theme") == "dark"
    page.wait_for_timeout(300)
    page.goto(f"{base_url}/ta/")
    assert page.locator("html").get_attribute("data-theme") == "dark"
    page.click(".top__tools button[name=theme][value=light]")
    page.wait_for_timeout(300)
    page.reload()
    assert page.locator("html").get_attribute("data-theme") == "light"


def test_organisation_name_only_shows_for_ngos(page: Page, base_url):
    page.goto(f"{base_url}/en/accounts/signup/")
    org = page.locator("#id_org_name_group")
    expect(org).to_be_hidden()
    page.check("input[name=role][value=ngo]")
    expect(org).to_be_visible()
    page.check("input[name=role][value=recipient]")
    expect(org).to_be_hidden()
