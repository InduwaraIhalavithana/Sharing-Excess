"""Translations are a feature: every site string exists in Sinhala and Tamil, and no English is left on the pages."""

import re
from html.parser import HTMLParser
from pathlib import Path

import polib
import pytest
from django.conf import settings

LOCALE = Path(settings.BASE_DIR) / "locale"
PAGES = [
    "/{lang}/",
    "/{lang}/accounts/login/",
    "/{lang}/accounts/signup/",
    "/{lang}/accounts/login/code/",
    "/{lang}/accounts/password/reset/",
    "/{lang}/food/",
    "/{lang}/food/?view=map",
    "/{lang}/events/",
    "/{lang}/ngos/",
    "/{lang}/about/",
    "/{lang}/contact/",
    "/{lang}/help/",
    "/{lang}/privacy/",
    "/{lang}/terms/",
    "/{lang}/no-such-page/",
]
# Text that is the same in every language: brand, numbers, units, map credits, language names in the switcher.
ALLOWED = {
    "Sharing Excess",
    "Induwara Ihalavithana",  # the creator's name (About page), written the same in every language
    "you@example.com",
    "Leaflet",
    "EN",
    "km",
    "ODbL",
    "geoBoundaries",
    "OpenStreetMap",
    "©",
    "·",
    "kg",
}
LATIN_WORD = re.compile(r"[A-Za-z]{3,}")


@pytest.mark.parametrize("lang", ["si", "ta"])
def test_every_site_string_is_translated(lang):
    po = polib.pofile(str(LOCALE / lang / "LC_MESSAGES" / "django.po"))
    own = [e for e in po if "allauth" not in [o[0] for o in e.occurrences]]
    untranslated = [e.msgid for e in own if not e.translated()]
    assert not untranslated, untranslated
    assert not [e.msgid for e in po if "fuzzy" in e.flags]


@pytest.mark.parametrize("lang", ["si", "ta"])
def test_placeholders_survive_translation(lang):
    po = polib.pofile(str(LOCALE / lang / "LC_MESSAGES" / "django.po"))
    pattern = re.compile(r"%\(\w+\)[sd]|%[sd]|\{\w+\}")
    for e in po:
        if not e.translated():
            continue
        # Sinhala and Tamil have two forms like English (plural=(n != 1)): form 0 matches msgid, form 1 msgid_plural.
        pairs = (
            [(e.msgstr_plural[0], e.msgid), (e.msgstr_plural[1], e.msgid_plural)]
            if e.msgid_plural
            else [(e.msgstr, e.msgid)]
        )
        for target, source in pairs:
            assert sorted(pattern.findall(target)) == sorted(pattern.findall(source)), source


@pytest.mark.parametrize("lang", ["si", "ta"])
def test_every_translation_comes_from_our_dictionaries(lang):
    """makemessages fills new strings with "fuzzy" guesses from similar ones ("Delete my account" became "Create an
    account"). Only text from locale/*_si_ta.py may ship."""
    import importlib
    import sys

    sys.path.insert(0, str(LOCALE))
    names = [
        "site",
        "domain",
        "public",
        "account",
        "jobs",
        "privacy",
        "privacy7b",
        "quality",
        "refresh",
        "safety7e",
        "robust",
        "help",
        "allauth",
        "django",
        "admin",
    ]
    singles: dict[str, tuple[str, str]] = {}
    for name in names:
        singles = {**importlib.import_module(f"{name}_si_ta").TR, **singles}  # earlier files win, as in the build
    idx = {"si": 0, "ta": 1}[lang]
    po = polib.pofile(str(LOCALE / lang / "LC_MESSAGES" / "django.po"))
    stray = [
        e.msgid
        for e in po
        if e.msgstr and not e.msgctxt and not e.msgid_plural and singles.get(e.msgid, ("", ""))[idx] != e.msgstr
    ]
    assert stray == []


class VisibleText(HTMLParser):
    SKIP = {"script", "style", "title", "svg"}

    def __init__(self):
        super().__init__()
        self.depth = 0
        self.texts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.depth += 1
        for name, value in attrs:
            if name in {"placeholder", "aria-label", "title", "alt"} and value and tag != "a":
                self.texts.append(value)

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.depth -= 1

    def handle_data(self, data):
        if not self.depth and data.strip():
            self.texts.append(data.strip())


@pytest.mark.django_db
@pytest.mark.parametrize("lang", ["si", "ta"])
@pytest.mark.parametrize("page", PAGES)
def test_no_english_left_on_the_page(client, lang, page):
    html = client.get(page.format(lang=lang)).content.decode()
    parser = VisibleText()
    parser.feed(html)
    leftovers = []
    for text in parser.texts:
        rest = text
        for allowed in ALLOWED:
            rest = rest.replace(allowed, " ")
        if LATIN_WORD.search(rest):
            leftovers.append(text)
    assert not leftovers, leftovers
