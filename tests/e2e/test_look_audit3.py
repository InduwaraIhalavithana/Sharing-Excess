"""Audit 3 fix phase 5 (look polish), seen in a real browser: stat tiles on a phone and the card focus ring."""

import pytest
from playwright.sync_api import Page

from tests.e2e.conftest import LANGS, horizontal_overflow

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("warm_fonts")]

TILE_TOPS = "[...document.querySelectorAll('.stats--icons .stat')].map(e => Math.round(e.getBoundingClientRect().top))"


@pytest.mark.parametrize("lang", LANGS)
def test_home_stats_sit_two_per_row_on_a_phone(page: Page, base_url, lang):
    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(f"{base_url}/{lang}/")
    page.wait_for_selector(".stats--icons .stat")
    tops = page.evaluate(TILE_TOPS)
    assert len(tops) == 4
    assert len(set(tops)) == 2, f"four tiles should make two rows of two, tops: {tops}"
    assert not horizontal_overflow(page)


def test_the_tile_check_can_fail(page: Page, base_url):
    page.set_viewport_size({"width": 390, "height": 800})
    page.goto(f"{base_url}/en/")
    # CSSOM, because the CSP blocks an added <style> tag
    page.evaluate("document.querySelector('.stats--icons').style.gridTemplateColumns = 'minmax(0, 1fr)'")
    assert len(set(page.evaluate(TILE_TOPS))) == 4  # one per row: what the check above must refuse


def test_a_focused_card_has_a_ring_that_shows_on_any_picture(page: Page, base_url):
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(f"{base_url}/en/food/")
    page.wait_for_selector(".stretched")
    for _ in range(60):
        page.keyboard.press("Tab")
        if page.evaluate("document.activeElement.classList.contains('stretched')"):
            break
    ring = page.evaluate(
        """() => { const s = getComputedStyle(document.activeElement, '::after');
                   return {outline: s.outlineColor, width: s.outlineWidth, shadow: s.boxShadow}; }"""
    )
    assert ring["width"] == "3px", ring
    assert ring["shadow"] != "none", f"a second, dark ring is needed next to the yellow one: {ring}"
    assert ring["outline"] not in ring["shadow"], ring  # two different colours, so one of them always shows
