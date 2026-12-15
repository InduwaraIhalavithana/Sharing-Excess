"""The "next" address a form posts must never send the visitor to another site."""

import pytest

# A browser reads "/\host" the same as "//host". Django encodes the backslash in a redirect, so it would stay here
# anyway; it is still refused.
OFF_SITE = ["https://evil.example/", "//evil.example/", "/\\evil.example/"]


def _post(client, url, nxt, **data):
    response = client.post(url, {"next": nxt, **data})
    assert response.status_code == 302
    return response["Location"]


@pytest.mark.parametrize("nxt", OFF_SITE)
@pytest.mark.parametrize(
    ("url", "data", "fallback"),
    [
        ("/set-theme/", {"theme": "dark"}, "/"),
        ("/low-data/", {}, "/"),
        ("/en/report/", {"website": "filled by a bot"}, "/"),
        ("/en/report/", {"target_type": "listing", "target_id": "0"}, "/"),
    ],
)
def test_public_forms_stay_on_this_site(client, db, url, data, fallback, nxt):
    assert _post(client, url, nxt, **data) == fallback


@pytest.mark.parametrize("nxt", OFF_SITE)
def test_signed_in_forms_stay_on_this_site(client, recipient, nxt):
    client.force_login(recipient)
    assert _post(client, "/en/notifications/1/read/", nxt) == "/en/notifications/"
    # Each of these fails for a request that does not exist, and still has to choose where to go next.
    for action in ("answer", "step", "rate"):
        assert _post(client, f"/en/requests/999999/{action}/", nxt) == "/en/requests/999999/"


def test_a_path_on_this_site_is_still_followed(client, recipient):
    client.force_login(recipient)
    for url in ("/set-theme/", "/en/report/", "/en/notifications/1/read/", "/en/requests/999999/rate/"):
        assert _post(client, url, "/en/food/?q=rice", website="x") == "/en/food/?q=rice"


def test_a_next_value_that_is_a_route_name_does_not_break_the_page(client, recipient):
    client.force_login(recipient)
    for url in ("/en/report/", "/en/requests/999999/rate/", "/en/notifications/1/read/"):
        assert client.post(url, {"next": "nowhere", "website": "x"}).status_code == 302
