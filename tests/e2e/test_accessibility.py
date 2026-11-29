"""Accessibility: axe-core (WCAG 2.2 A and AA rules) finds no violations on any page, in every language and theme.

axe runs inside the page. It is injected through the DevTools protocol (page.evaluate), which the site's strict CSP
does not apply to, so the policy stays exactly as visitors get it.
"""

import re
from importlib import resources

import pytest
from playwright.sync_api import Page

from tests.e2e.conftest import BASE_URL, LANGS, THEMES, set_theme
from tests.e2e.test_layout import PAGES
from tests.e2e.test_signed_in import SIGNED_IN_PAGES, sign_up

pytestmark = pytest.mark.e2e

AXE = resources.files("axe_playwright_python").joinpath("axe.min.js").read_text(encoding="utf-8")
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]


def violations(page: Page) -> list[str]:
    page.evaluate(AXE)
    result = page.evaluate(
        "async (tags) => await axe.run(document, {runOnly: {type: 'tag', values: tags}, resultTypes: ['violations']})",
        TAGS,
    )
    found = []
    for v in result["violations"]:
        where = "; ".join(" ".join(n["target"]) for n in v["nodes"][:4])
        found.append(f"{v['impact']} {v['id']}: {v['help']} ({len(v['nodes'])}x: {where})")
    return found


def check(page: Page, url: str) -> list[str]:
    page.goto(url)
    page.wait_for_load_state("networkidle")
    return [f"{url}: {v}" for v in violations(page)]


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("lang", LANGS)
def test_public_pages_have_no_accessibility_violations(page: Page, lang, theme):
    page.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    set_theme(page, theme)
    found: list[str] = []
    for path in [*PAGES, "/{lang}/food/?view=map"]:
        found += check(page, BASE_URL + path.format(lang=lang))
    for listing in ["/{lang}/food/", "/{lang}/events/", "/{lang}/ngos/"]:  # the first detail page of each
        page.goto(BASE_URL + listing.format(lang=lang))
        href = page.locator(".stretched").first.get_attribute("href")
        found += check(page, BASE_URL + href)
    assert found == [], "\n".join(found)


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("role", ["donor", "recipient"])
def test_signed_in_pages_have_no_accessibility_violations(page: Page, role, theme):
    page.route(re.compile(r"tile\.openstreetmap\.org"), lambda route: route.fulfill(status=204))
    set_theme(page, theme)
    sign_up(page, role)
    pages = [*SIGNED_IN_PAGES, "/{lang}/settings/privacy/delete/"]
    pages += ["/{lang}/food/new/"] if role == "donor" else []
    found: list[str] = []
    for lang in LANGS:
        for path in pages:
            found += check(page, BASE_URL + path.format(lang=lang))
    assert found == [], "\n".join(found)


def test_phone_width_has_no_accessibility_violations(page: Page):
    """The phone layout has its own menu and controls."""
    page.set_viewport_size({"width": 390, "height": 844})
    found: list[str] = []
    for path in ["/en/", "/en/food/", "/en/events/"]:
        found += check(page, BASE_URL + path)
    page.locator("details.menu--nav > summary").click()
    found += [f"open menu: {v}" for v in violations(page)]
    assert found == [], "\n".join(found)
