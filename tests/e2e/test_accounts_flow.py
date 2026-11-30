"""Sign up, confirm with the emailed code, sign out, sign in with a code, in Sinhala and Tamil too.
Accounts use *@e2e.example.test addresses (never real people); the local Mailpit inbox catches the emails."""

import time

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.conftest import latest_code

pytestmark = pytest.mark.e2e


@pytest.mark.parametrize("lang", ["en", "si", "ta"])
def test_sign_up_confirm_sign_out_and_sign_in_with_a_code(page: Page, base_url, lang):
    email = f"e2e-{lang}-{int(time.time() * 1000)}@e2e.example.test"
    page.goto(f"{base_url}/{lang}/accounts/signup/")
    page.fill("#id_name", "E2E Person")
    page.fill("#id_email", email)
    page.fill("#id_password1", "rice-and-curry-e2e-42")
    page.fill("#id_password2", "rice-and-curry-e2e-42")
    page.check("input[name=role][value=donor]")
    page.select_option("#id_district", label={"en": "Kandy", "si": "මහනුවර", "ta": "கண்டி"}[lang])
    page.click("form.form button[type=submit]")

    page.wait_for_url(f"**/{lang}/accounts/confirm-email/")
    page.fill("input[name=code]", latest_code(email))
    page.click("form.form button[type=submit]")
    expect(page.locator("summary.avatar")).to_be_visible()

    page.click("summary.avatar")
    page.click(".top__tools .menu__panel form button[type=submit]")
    expect(page.locator(".top__tools > a[href*='/accounts/login/']")).to_be_visible()

    page.goto(f"{base_url}/{lang}/accounts/login/code/")
    page.fill("input[name=email]", email)
    page.click("form.form button[type=submit]")
    page.wait_for_url(f"**/{lang}/accounts/login/code/confirm/")
    page.fill("input[name=code]", latest_code(email))
    page.click("form.form button[type=submit]")
    expect(page.locator("summary.avatar")).to_be_visible()


def test_wrong_password_shows_a_translated_error(page: Page, base_url):
    page.goto(f"{base_url}/ta/accounts/login/")
    page.fill("input[name=login]", "nobody@e2e.example.test")
    page.fill("input[name=password]", "not-the-password")
    page.click("form.form button[type=submit]")
    expect(page.locator(".alert--error, .errors").first).to_contain_text("கடவுச்சொல்")
