"""Audit 3 fix phase 5 (look polish): the sign-up side panel is filled, essentials use the green family,
phones show the home stats in two columns, cards have a focus ring that shows on any picture, and the hero text is
not hidden until a script runs."""

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.django_db
CSS = Path("static/src/app.css").read_text(encoding="utf-8")
EMOJI = re.compile("[\U0001f300-\U0001faff☀-☄☆-➿⭐️]")


def side_panel(client, path):
    html = client.get(path).content.decode()
    match = re.search(r'<aside class="auth__side".*?</aside>', html, flags=re.S)
    assert match, path
    return match.group(0)


@pytest.mark.parametrize("path", ["/en/accounts/signup/", "/en/accounts/login/"])
def test_the_entrance_side_panel_is_filled_with_steps_and_line_icons(client, path):
    panel = side_panel(client, path)
    assert panel.count("<svg") >= 6  # three sample rows and three steps, each with an icon
    for step in ("Post it", "Ask for it", "Pass it on"):
        assert step in panel
    assert not EMOJI.search(panel)


def test_the_side_panel_check_can_fail():
    assert not re.search(r"Post it", '<aside class="auth__side">Good food</aside>')
    assert EMOJI.search("🍛 Rice")


def test_the_essentials_blue_is_gone():
    assert "sky" not in CSS.lower()
    for path in Path("templates").rglob("*.html"):
        assert "c-sky" not in path.read_text(encoding="utf-8"), path
    assert "--essential:" in CSS


def test_the_home_hero_is_not_hidden_until_a_script_runs(client):
    html = client.get("/en/").content.decode()
    hero = re.search(r'<section class="home-hero">.*?</section>', html, flags=re.S)
    assert hero
    assert "data-reveal" not in hero.group(0)  # opacity 0 until JS ran kept the first paint (LCP) waiting
    assert "data-rise" in hero.group(0)  # it still moves in, but by position only, never by opacity
    rise = re.search(r"@keyframes rise \{.*?\}\s*\}", CSS, flags=re.S)
    assert rise
    assert "opacity" not in rise.group(0)


def test_no_blue_is_left_on_the_essentials_pictures_or_chips():
    for blue in ("#DCE8F6", "#8FB0D8", "#0C1420"):
        assert blue not in CSS, blue
