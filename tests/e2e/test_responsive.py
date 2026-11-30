"""Window sizes and Windows scaling: the header and pages fit at every width from a small phone to 1920 px, in every
language, signed in and out, and stay usable while browsing and switching language.

1280, 1536 and 1745 px are a 1920 px screen at Windows 150 %, 125 % and 110 %; Sinhala and Tamil words are longer, so
they are checked at every width too.
"""

import re

import pytest
from playwright.sync_api import Page

from tests.e2e.conftest import BASE_URL, LANGS, overflow_report, real_font_in_use
from tests.e2e.test_signed_in import sign_up

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("warm_fonts")]

ALL_WIDTHS = [360, 390, 430, 600, 768, 900, 1024, 1100, 1180, 1280, 1366, 1440, 1536, 1745, 1920, 2560]
MENU_MAX = 1023  # up to this width the header shows the menu button
TABBAR_MAX = 760  # up to this width the tab bar shows too


# The header can run past its column without leaving the window, which the overflow check alone would accept.
HEADER_PAST_COLUMN_JS = """() => {
  const row = document.querySelector('.top__row');
  const right = row.getBoundingClientRect().right - parseFloat(getComputedStyle(row).paddingRight);
  const kids = [...row.querySelectorAll('.nav a, .top__tools > *')].filter((e) => e.checkVisibility());
  return Math.max(0, ...kids.map((e) => e.getBoundingClientRect().right - right));
}"""
SQUEEZED_JS = """() => [
  ...[...document.querySelectorAll('.btn, .seg a, .kind-tabs a')]
    .filter((e) => e.checkVisibility() && e.clientWidth > 2 && e.scrollWidth > e.clientWidth + 1),
  ...[...document.querySelectorAll('.ticker li > :nth-child(2)')]
    .filter((e) => e.checkVisibility() && e.getBoundingClientRect().width < 70),
].map((e) => e.textContent.trim().slice(0, 40))"""


def check_fits(page: Page, where: str) -> None:
    report = overflow_report(page)
    assert report["max"] <= 0, f"{where}: sticks out by {report['max']}px: {report['offenders']}"
    past_column = page.evaluate(HEADER_PAST_COLUMN_JS)
    assert past_column <= 1, f"{where}: the header runs {past_column:.0f}px past the page column"
    height = page.evaluate("document.querySelector('.top__row').getBoundingClientRect().height")
    assert height < 90, f"{where}: the header wrapped onto two lines ({height:.0f}px)"
    wrapped = page.evaluate(
        "[...document.querySelectorAll('.top .btn, .top .nav a')]"
        ".filter(e => e.offsetParent && e.getBoundingClientRect().height > 52).length"
    )
    assert wrapped == 0, f"{where}: a header button wrapped its text"


def language_and_theme_reachable(page: Page, where: str) -> None:
    menu = page.locator(".menu--nav > summary").is_visible()
    sign_in = "a[href*='/accounts/login/']"
    if menu:
        page.click(".menu--nav > summary")
        if not page.locator("summary.avatar").count():
            assert page.locator(f".menu--nav {sign_in}").is_visible(), f"{where}: no way to sign in"
        assert page.locator(".menu--nav [data-lang-link]").first.is_visible(), (
            f"{where}: no language switch in the menu"
        )
        assert page.locator(".menu--nav button[name=theme]").first.is_visible(), f"{where}: no theme switch in the menu"
        check_fits(page, f"{where}, menu open")
        page.click(".menu--nav > summary")
    else:
        if not page.locator("summary.avatar").count():
            assert page.locator(f".top__tools > {sign_in}").is_visible(), f"{where}: no way to sign in"
        assert page.locator(".top__tools [data-lang-link]").first.is_visible(), f"{where}: no language switch"
        assert page.locator(".top__tools button[name=theme]").first.is_visible(), f"{where}: no theme switch"


@pytest.mark.parametrize("lang", LANGS)
def test_header_and_home_fit_every_width_signed_out(page: Page, lang):
    for width in ALL_WIDTHS:
        page.set_viewport_size({"width": width, "height": 800})
        page.goto(f"{BASE_URL}/{lang}/")
        where = f"/{lang}/ at {width}px"
        check_fits(page, where)
        language_and_theme_reachable(page, where)


def test_header_and_pages_fit_every_width_signed_in(page: Page):
    page.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    sign_up(page, "donor")
    for lang in LANGS:
        for path in ("/dashboard/", "/food/new/", "/food/?kind=essentials"):
            for width in ALL_WIDTHS:
                page.set_viewport_size({"width": width, "height": 800})
                page.goto(f"{BASE_URL}/{lang}{path}")
                check_fits(page, f"/{lang}{path} signed in at {width}px")
        page.set_viewport_size({"width": 390, "height": 800})
        page.goto(f"{BASE_URL}/{lang}/dashboard/")
        language_and_theme_reachable(page, f"/{lang}/dashboard/ signed in at 390px")


def test_the_check_itself_notices_cut_off_content(page: Page):
    """The page clips sideways overflow, which once hid real problems from the tests. Break it on purpose."""
    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(f"{BASE_URL}/en/")
    assert overflow_report(page)["max"] == 0
    page.evaluate("document.querySelector('.brand').style.marginLeft = '380px'")
    assert overflow_report(page)["max"] > 0


def open_link(page: Page, width: int, href_part: str) -> None:
    """Follow a main link the way a person would at this width: the tab bar or menu on a phone, the nav otherwise."""
    if width <= MENU_MAX:
        tab = page.locator(f".tabbar a[href*='{href_part}']")
        if width <= TABBAR_MAX and tab.count():
            tab.first.click()
        else:
            page.click(".menu--nav > summary")
            page.locator(f".menu--nav .menu__links a[href*='{href_part}']").first.click()
    else:
        page.locator(f".top .nav a[href*='{href_part}']").first.click()
    page.wait_for_load_state("domcontentloaded")


def switch_language(page: Page, width: int, lang: str) -> None:
    if width <= MENU_MAX:
        page.click(".menu--nav > summary")
        page.locator(f".menu--nav [data-lang-link][lang={lang}]").click()
    else:
        page.locator(f".top__tools [data-lang-link][lang={lang}]").click()
    page.wait_for_load_state("domcontentloaded")


@pytest.mark.parametrize("width", [390, 768, 1280, 1536], ids=["phone", "tablet", "windows-150", "windows-125"])
def test_browsing_and_switching_language_keeps_everything_fitting(page: Page, width):
    page.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    page.set_viewport_size({"width": width, "height": 800 if width > MENU_MAX else 844})
    page.goto(f"{BASE_URL}/en/")
    check_fits(page, f"home at {width}px")

    open_link(page, width, "/food/")
    assert "/en/food/" in page.url
    check_fits(page, f"find at {width}px")

    page.locator(".food .stretched").first.click()
    page.wait_for_load_state("domcontentloaded")
    listing = re.search(r"/food/(\d+)/", page.url).group(1)
    page.mouse.wheel(0, 500)
    check_fits(page, f"a listing at {width}px")

    for lang in ("si", "ta", "en"):
        switch_language(page, width, lang)
        assert f"/{lang}/food/{listing}/" in page.url, f"switching to {lang} should stay on the same listing"
        assert page.locator("html").get_attribute("lang") == lang
        check_fits(page, f"listing in {lang} at {width}px")

    switch_language(page, width, "si")
    for part in ("/events/", "/ngos/", "/about/", "/food/"):
        if width <= TABBAR_MAX and part in ("/ngos/", "/about/"):
            page.click(".menu--nav > summary")
            page.locator(f".menu--nav .menu__links a[href*='{part}']").first.click()
            page.wait_for_load_state("domcontentloaded")
        else:
            open_link(page, width, part)
        assert f"/si{part}" in page.url, f"the Sinhala {part} link should stay in Sinhala"
        check_fits(page, f"/si{part} at {width}px")


@pytest.mark.parametrize("lang", LANGS)
def test_food_and_essentials_tabs_are_all_visible_on_a_phone(page: Page, lang):
    """They sit in a scroll area, so the overflow check skips them; none may be cut off."""
    page.set_viewport_size({"width": 360, "height": 800})
    page.goto(f"{BASE_URL}/{lang}/food/")
    for box in page.locator(".kind-tabs a").evaluate_all("els => els.map(e => e.getBoundingClientRect().right)"):
        assert box <= 360


@pytest.mark.parametrize(("lang", "family"), [("si", "Noto Sans Sinhala"), ("ta", "Noto Sans Tamil")])
def test_the_checks_measure_the_real_fonts(page: Page, lang, family):
    page.goto(f"{BASE_URL}/{lang}/accounts/login/")
    assert real_font_in_use(page, family)


# A long Sinhala or Tamil word that only just fits is broken mid-word by overflow-wrap instead of sticking out.
SPLIT_WORD_JS = r"""() => [...document.querySelectorAll('h1, h2, .btn, .tile b')].filter((el) => {
  if (!el.checkVisibility()) return false;
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    for (const m of walk.currentNode.data.matchAll(/[^\s\-­\/]+/g)) {
      const r = document.createRange();
      r.setStart(walk.currentNode, m.index);
      r.setEnd(walk.currentNode, m.index + m[0].length);
      const tops = new Set([...r.getClientRects()].filter((c) => c.width > 1).map((c) => Math.round(c.top)));
      if (tops.size > 1) return true;
    }
  }
  return false;
}).map((el) => el.textContent.trim().slice(0, 40))"""

EVERY_PAGE = ["", "food/", "food/?kind=essentials", "events/", "ngos/", "about/", "contact/", "help/", "privacy/"]
EVERY_PAGE += ["terms/", "accounts/login/", "accounts/signup/", "accounts/password/reset/", "accounts/login/code/"]


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("width", [360, 390, 768, 1280, 1536, 1920])
def test_every_public_and_account_page_fits(page: Page, lang, width):
    page.set_viewport_size({"width": width, "height": 800})
    problems = []
    for path in EVERY_PAGE:
        page.goto(f"{BASE_URL}/{lang}/{path}")
        report = overflow_report(page)
        if report["max"] > 0:
            problems.append((path, report["offenders"]))
        split = page.evaluate(SPLIT_WORD_JS)
        squeezed = page.evaluate(SQUEEZED_JS)
        if squeezed:
            problems.append((path, "cut off or squeezed", squeezed))
        if split:
            problems.append((path, "word broken in two", split))
    assert not problems, f"{lang} at {width}px: {problems}"
