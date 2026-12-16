"""Audit 3 cleanup (phase 3): one place for the "open request" statuses, the stock self-check, complexity limits."""

import re
from pathlib import Path

import pytest

from apps.listings.models import Listing
from apps.listings.tasks import stock_self_check
from apps.requests import machine
from apps.requests.models import FoodRequest

ROOT = Path(__file__).resolve().parents[2]


def test_open_statuses_are_defined_once_in_the_state_machine():
    S = FoodRequest.Status
    assert machine.OPEN == (S.PENDING, S.ACCEPTED, S.COLLECTED)  # a tuple: metrics emit them in this order
    assert not set(machine.OPEN) & machine.FINAL  # in progress means not finished (completed holds stock but is final)


def test_no_module_spells_the_open_statuses_out_again():
    pattern = re.compile(r"""["']pending["']\s*,\s*["']accepted["']\s*,\s*["']collected["']""")
    offenders = [
        str(path.relative_to(ROOT))
        for path in (ROOT / "apps").rglob("*.py")
        if "migrations" not in path.parts and pattern.search(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []


@pytest.mark.django_db
def test_stock_self_check_looks_at_every_listing_not_only_open_ones(make_listing):
    """The task's docstring says "every listing": a closed listing that lost stock is still a bug to report."""
    listing = make_listing(quantity="5")
    Listing.objects.filter(pk=listing.pk).update(status=Listing.Status.CLOSED, quantity_available=2)
    assert stock_self_check() == 1


# ---------- the .po freshness check (scripts/check_translations_current.py) ----------


def _load_check():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "check_translations_current", ROOT / "scripts/check_translations_current.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _catalogue(tmp_path, name, entries, occurrence="apps/a.py:1", date="2026-01-01 10:00+0530"):
    import polib

    po = polib.POFile()
    po.metadata = {"Language": "si", "Plural-Forms": "nplurals=2; plural=(n != 1);", "POT-Creation-Date": date}
    for msgid, msgstr in entries.items():
        po.append(polib.POEntry(msgid=msgid, msgstr=msgstr, occurrences=[tuple(occurrence.split(":"))]))
    path = tmp_path / name
    po.save(str(path))
    return path


def test_the_po_check_ignores_line_numbers_and_dates_but_not_texts(tmp_path):
    check = _load_check()
    base = check.content(_catalogue(tmp_path, "a.po", {"Hello": "ආයුබෝවන්"}))
    moved = check.content(_catalogue(tmp_path, "b.po", {"Hello": "ආයුබෝවන්"}, "apps/b.py:99", "2027-02-02 09:00+0530"))
    assert check.differences(base, moved) == []
    changed = check.content(_catalogue(tmp_path, "c.po", {"Hello": "වෙනස්"}))
    assert check.differences(base, changed) == ["translation differs: 'Hello'"]
    added = check.content(_catalogue(tmp_path, "d.po", {"Hello": "ආයුබෝවන්", "New": ""}))
    assert check.differences(base, added) == ["missing from the committed file: 'New'"]
    removed = check.content(_catalogue(tmp_path, "e.po", {}))
    assert check.differences(base, removed) == ["no longer used by the code: 'Hello'"]


# ---------- a second copy of the project must not reach the real stack (audit 3, Low 7) ----------


@pytest.mark.parametrize("launcher", ["setup.bat", "start-services.bat", "stop-services.bat"])
def test_every_launcher_checks_the_folder_before_it_touches_docker_compose(launcher):
    text = (ROOT / launcher).read_text(encoding="utf-8")
    guard = text.find("check-project-folder.ps1")
    first_compose = text.find("docker compose")
    assert guard != -1, f"{launcher} does not run the folder check"
    assert guard < first_compose, f"{launcher} runs docker compose before the folder check"
    assert (ROOT / "scripts" / "check-project-folder.ps1").is_file()


# ---------- one icon system: line icons on the home page and in the admin food list (audit 3, question 4) ----------

EMOJI = re.compile("[\U0001f300-\U0001faff\u2600-\u2604\u2606-\u27bf\u2b50\ufe0f]")


def _without_scripts(response):
    return re.sub(r"<script.*?</script>", "", response.content.decode(), flags=re.S)


@pytest.mark.parametrize("lang", ["en", "si", "ta"])
def test_the_home_page_shows_line_icons_for_categories_not_emoji(client, make_listing, lang):
    make_listing(title="Rice and curry")
    body = _without_scripts(client.get(f"/{lang}/"))
    assert not EMOJI.findall(body)
    for icon in ("soup", "wheat", "shirt", "baby"):  # a few of the category tiles
        assert f"#i-{icon}" in body
    assert body.count("tile__icon") >= 11  # one per food and essentials tile ("other" has none), none left as text


@pytest.mark.parametrize("lang", ["en", "si", "ta"])
def test_the_admin_food_list_has_no_emoji(client, admin_user, make_listing, lang):
    make_listing(title="Rice and curry")
    client.force_login(admin_user)
    response = client.get(f"/{lang}/admin/listings/listing/")
    assert response.status_code == 200
    assert not EMOJI.findall(_without_scripts(response))


def test_no_emoji_table_is_left_in_the_code():
    from apps.listings import models

    assert not hasattr(models, "CATEGORY_EMOJI")
    assert not hasattr(models.Listing, "emoji")
