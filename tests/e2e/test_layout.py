"""Definition of done: every page, three languages, two themes, five widths: no sideways scroll, no console errors."""

import pytest
from playwright.sync_api import Page

from tests.e2e.conftest import LANGS, THEMES, WIDTHS, horizontal_overflow, set_theme

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("warm_fonts")]

PAGES = [
    "/{lang}/",
    "/{lang}/accounts/login/",
    "/{lang}/accounts/signup/",
    "/{lang}/accounts/login/code/",
    "/{lang}/accounts/password/reset/",
    "/{lang}/food/",
    "/{lang}/events/",
    "/{lang}/ngos/",
    "/{lang}/about/",
    "/{lang}/contact/",
    "/{lang}/help/",
    "/{lang}/privacy/",
    "/{lang}/terms/",
]
DETAIL_LISTS = ["/{lang}/food/", "/{lang}/events/", "/{lang}/ngos/"]


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("path", PAGES)
def test_no_sideways_scroll_and_no_console_errors(page: Page, console_errors, base_url, path, lang, theme):
    set_theme(page, theme)
    url = base_url + path.format(lang=lang)
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 900})
        page.goto(url)
        assert page.locator("html").get_attribute("lang") == lang
        assert page.locator("html").get_attribute("data-theme") == theme
        assert horizontal_overflow(page) <= 0, f"{url} scrolls sideways at {width}px"
    assert console_errors == [], "\n".join(console_errors)


@pytest.mark.parametrize("lang", LANGS)
def test_fonts_for_the_language_load(page: Page, base_url, lang):
    page.goto(f"{base_url}/{lang}/")
    family = {"en": "Noto Sans", "si": "Noto Sans Sinhala", "ta": "Noto Sans Tamil"}[lang]
    loaded = page.evaluate(
        "async () => { await document.fonts.ready;"
        " return [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family) }"
    )
    assert any(family in f for f in loaded), loaded


def test_page_width_is_used_on_wide_screens(page: Page, base_url):
    page.set_viewport_size({"width": 1920, "height": 1000})
    page.goto(f"{base_url}/en/accounts/signup/")
    width = page.evaluate("document.querySelector('.auth').getBoundingClientRect().width")
    assert width > 1600, "content should fill the page-width token on wide screens, not sit in a narrow column"


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("listing_page", DETAIL_LISTS)
def test_detail_pages_fit_every_width(page: Page, console_errors, base_url, listing_page, lang):
    """The first listing, event and organisation (from the demo data) at every width."""
    page.goto(base_url + listing_page.format(lang=lang))
    link = page.locator(".stretched").first
    href = link.get_attribute("href")
    assert href, "the demo data should give every list at least one item"
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 900})
        page.goto(base_url + href)
        assert horizontal_overflow(page) <= 0, f"{href} scrolls sideways at {width}px"
    assert console_errors == [], "\n".join(console_errors)
