"""Browser tests (Playwright) against a running site. Run with:  docker compose --profile e2e run --rm e2e
They need no Django: they drive the site like a person, and read emailed codes from Mailpit's API."""

import json
import os
import re
import time
import urllib.request

import pytest
from playwright.sync_api import Page

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8200").rstrip("/")
MAILPIT_URL = os.environ.get("MAILPIT_URL", "http://localhost:8203").rstrip("/")
WIDTHS = [390, 1280, 1536, 1745, 1920]
LANGS = ["en", "si", "ta"]
THEMES = ["light", "dark"]
LOCAL_URL = "http://localhost:" + str(urllib.parse.urlparse(BASE_URL).port or 80)  # a secure context, same site


@pytest.fixture(scope="session")
def base_url() -> str:
    return BASE_URL


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    # Production is HTTPS. Secure-context features (the service worker) need HTTPS or localhost, so "localhost" in
    # the test browser points at the site's container (LOCAL_URL).
    host = urllib.parse.urlparse(BASE_URL).hostname
    args = [*browser_type_launch_args.get("args", [])]
    if host not in ("localhost", "127.0.0.1"):
        args.append(f"--host-resolver-rules=MAP localhost {host}")
    return {**browser_type_launch_args, "args": args}


@pytest.fixture
def browser_context_args(browser_context_args):
    # Reduced motion keeps colour checks and screenshots steady (lesson from ConferenceHub).
    return {**browser_context_args, "reduced_motion": "reduce", "locale": "en-GB"}


@pytest.fixture
def console_errors(page: Page) -> list[str]:
    errors: list[str] = []

    def on_console(msg) -> None:
        # Chrome ignores COOP on plain-http hosts other than localhost (CI reaches the site as http://web:8004).
        # Production runs on HTTPS, where the header applies, so this one notice is not a site error.
        if msg.type == "error" and not msg.text.startswith("The Cross-Origin-Opener-Policy header has been ignored"):
            errors.append(f"{msg.text} @ {msg.location.get('url')}:{msg.location.get('lineNumber')}")

    page.on("console", on_console)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    return errors


def set_theme(page: Page, theme: str) -> None:
    page.context.add_cookies([{"name": "theme", "value": theme, "url": BASE_URL}])


# Visible elements that stick out past the window's left or right edge. The page clips sideways overflow
# (html { overflow-x: clip }), so comparing scrollWidth with clientWidth alone would hide a cut-off header or card.
# Elements inside their own scroll or clip area (chip rows, the marquee, the map) are judged by that area instead.
OVERFLOW_JS = """() => {
  const vw = document.documentElement.clientWidth;
  const clipped = (el) => {
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
      const ox = getComputedStyle(a).overflowX;
      if (ox !== 'visible') return true;
    }
    return false;
  };
  const out = [];
  for (const el of document.body.querySelectorAll('*')) {
    if (!el.checkVisibility({visibilityProperty: true, contentVisibilityAuto: true})) continue;
    if (el.closest('.hp')) continue;  // the spam-trap field is parked off-screen on purpose
    if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const over = Math.max(r.right - vw, -r.left);
    if (over > 1 && !clipped(el)) {
      const name = [el.tagName.toLowerCase() + (el.id ? '#' + el.id : ''), ...el.classList].join('.');
      out.push([Math.round(over), name]);
    }
  }
  const page = document.documentElement.scrollWidth - vw;
  return {max: Math.max(page, ...out.map(o => o[0]), 0), offenders: out.slice(0, 6)};
}"""


def overflow_report(page: Page) -> dict:
    return page.evaluate(OVERFLOW_JS)


def horizontal_overflow(page: Page) -> int:
    """How many pixels the page or any visible element sticks out sideways (0 = everything fits)."""
    return overflow_report(page)["max"]


def latest_code(to: str, timeout: float = 15) -> str:
    """The 6-digit code from the newest email to this address in Mailpit."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        url = f"{MAILPIT_URL}/api/v1/search?query=" + urllib.parse.quote(f"to:{to}") + "&limit=1"
        with urllib.request.urlopen(url, timeout=5) as resp:  # noqa: S310  local test inbox
            found = json.load(resp)["messages"]
        if found:
            with urllib.request.urlopen(f"{MAILPIT_URL}/api/v1/message/{found[0]['ID']}", timeout=5) as resp:  # noqa: S310
                body = json.load(resp)["Text"]
            match = re.search(r"\b(\d{6})\b", body)
            if match:
                return match.group(1)
        time.sleep(0.5)
    raise AssertionError(f"no code emailed to {to}")


def latest_link(to: str, contains: str, timeout: float = 15) -> str:
    """The link holding `contains` in the newest email to this address in Mailpit."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        url = f"{MAILPIT_URL}/api/v1/search?query=" + urllib.parse.quote(f"to:{to}") + "&limit=1"
        with urllib.request.urlopen(url, timeout=5) as resp:  # noqa: S310  local test inbox
            found = json.load(resp)["messages"]
        if found:
            with urllib.request.urlopen(f"{MAILPIT_URL}/api/v1/message/{found[0]['ID']}", timeout=5) as resp:  # noqa: S310
                body = json.load(resp)["Text"]
            match = re.search(r"https?://\S+" + re.escape(contains) + r"\S*", body)
            if match:
                return match.group(0)
        time.sleep(0.5)
    raise AssertionError(f"no {contains} link emailed to {to}")


import urllib.parse  # noqa: E402  (used above; kept at the end to group test helpers)


@pytest.fixture
def warm_fonts(page: Page):
    """A returning visitor. The Sinhala and Tamil fonts are font-display: optional, so a first visit shows a fallback
    font and only later visits show the real, wider one. Width checks on a first visit measure the wrong letters."""
    for lang in LANGS:
        page.goto(f"{BASE_URL}/{lang}/")
        page.evaluate("Promise.all([...document.fonts].map((f) => f.load()))")
    page.context.clear_cookies()
    page.goto("about:blank")


def real_font_in_use(page: Page, family: str) -> bool:
    """Whether text really renders in this font: document.fonts.status alone says 'loaded' for the fallback too."""
    client = page.context.new_cdp_session(page)
    client.send("DOM.enable")
    client.send("CSS.enable")
    root = client.send("DOM.getDocument")["root"]["nodeId"]
    node = client.send("DOM.querySelector", {"nodeId": root, "selector": "h1"})["nodeId"]
    fonts = client.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
    return any(f["familyName"].startswith(family) and f["isCustomFont"] for f in fonts)
