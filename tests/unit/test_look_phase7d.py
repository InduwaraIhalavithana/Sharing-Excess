"""Audit phase 7d (look pass findings A2-L8 to A2-L16): icons instead of emoji, clear request wording,
useful empty states, a translated file picker, and tours that follow the page order."""

import re
from pathlib import Path

import pytest

from apps.dashboard.tours import steps_for
from apps.listings.models import CATEGORY_ICON, Category
from apps.requests.models import FoodRequest
from apps.requests.services import change_status, create_request, respond

pytestmark = pytest.mark.django_db
S = FoodRequest.Status

# Emoji and pictographs, but not the star and the plus sign the pages use as plain text.
EMOJI = re.compile("[\U0001f300-\U0001faff\u2600-\u2604\u2606-\u27bf\u2b50\ufe0f]")


def page(client, path):
    response = client.get(path)
    assert response.status_code == 200, path
    return re.sub(r"<script.*?</script>", "", response.content.decode(), flags=re.S)  # tour text is not page text


def test_the_emoji_check_can_fail():
    assert EMOJI.search("Rice 🍛")
    assert EMOJI.search("📍 Use my location")
    assert not EMOJI.search("★ 5.0 \uff0b plain text")


def test_every_category_has_a_sprite_icon():
    sprite = Path("static/img/icons.svg").read_text(encoding="utf-8")
    assert set(CATEGORY_ICON) == set(Category.values)
    for name in CATEGORY_ICON.values():
        assert f'id="i-{name}"' in sprite, name
    assert 'id="i-lock"' in sprite


def test_member_pages_use_icons_not_emoji(client, make_listing, donor, recipient, make_ngo):
    listing = make_listing()
    listing.images.all().delete()  # no photo: the card shows the category icon
    req = create_request(recipient, listing.pk, 1)
    ngo = make_ngo()
    detail = f"/en/food/{listing.pk}/"
    checks = [
        (donor, ["/en/dashboard/", "/en/requests/", "/en/food/new/", f"/en/food/{listing.pk}/edit/", detail]),
        (recipient, ["/en/dashboard/", "/en/food/", detail, "/en/requests/", f"/en/requests/{req.pk}/"]),
        (ngo, ["/en/dashboard/", "/en/events/new/"]),
    ]
    for user, paths in checks:
        client.force_login(user)
        for path in paths:
            found = EMOJI.findall(page(client, path))
            assert not found, (path, found)


def test_admin_home_uses_icons_and_no_blue_tone(client, admin_user, make_listing):
    make_listing()
    client.force_login(admin_user)
    body = page(client, "/en/admin/")
    assert not EMOJI.findall(body) and "adm-tone-blue" not in body


def test_a_collected_request_is_not_called_held(client, make_listing, donor, recipient):
    listing = make_listing()
    req = create_request(recipient, listing.pk, 2)
    client.force_login(recipient)
    assert "2 portions held for you" in page(client, f"/en/food/{listing.pk}/")
    respond(donor, req.pk, accept=True)
    change_status(donor, req.pk, S.COLLECTED)
    body = page(client, f"/en/food/{listing.pk}/")
    assert "2 portions collected by you" in body and "held for you" not in body
    change_status(donor, req.pk, S.COMPLETED)
    body = page(client, f"/en/food/{listing.pk}/")
    assert "2 portions collected by you" in body and "held for you" not in body


def test_pickup_area_sits_in_the_main_column(client, make_listing):
    listing = make_listing()
    body = page(client, f"/en/food/{listing.pk}/")
    assert body.index("Pickup area") < body.index('id="request-panel"')


def test_empty_requests_page_explains_itself_per_role_and_tab(client, donor, recipient):
    client.force_login(donor)
    assert "No requests yet." in page(client, "/en/requests/") and "Accept a request" in page(client, "/en/requests/")
    assert "No completed requests yet." in page(client, "/en/requests/?tab=done")
    assert "Nothing has ended." in page(client, "/en/requests/?tab=closed")
    client.force_login(recipient)
    body = page(client, "/en/requests/")
    assert "No open requests." in body and "Pick it up" in body and "Nothing here yet." not in body


def test_file_inputs_are_our_own_picker(client, donor):
    client.force_login(donor)
    body = page(client, "/en/food/new/")
    assert "data-filepick" in body and "No file chosen" in body and "Choose files" in body
    assert 'data-many="Files chosen: {n}"' in body


def test_ngo_tour_starts_with_events_like_the_page(client, make_ngo):
    ngo = make_ngo()
    assert [s["target"] for s in steps_for("ngo", ngo_approved=True)] == ["my-events", "find-button", "stats"]
    client.force_login(ngo)
    body = page(client, "/en/dashboard/")
    for step in steps_for("ngo", ngo_approved=True):
        assert f'data-tour-target="{step["target"]}"' in body
    assert body.index('data-tour-target="my-events"') < body.index('data-tour-target="find-button"')


def test_cards_keep_the_badges_apart(client, make_listing):
    make_listing()
    body = page(client, "/en/food/")
    assert 'class="food__tags"' in body and "food__phone-tags" in body
