import pytest

pytestmark = pytest.mark.django_db


def test_health_reports_database_and_cache(client):
    response = client.get("/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "cache": "ok"}


def test_every_response_has_a_request_id(client):
    assert len(client.get("/en/")["X-Request-ID"]) == 32
    assert client.get("/en/", HTTP_X_REQUEST_ID="from-proxy")["X-Request-ID"] == "from-proxy"


def test_site_pages_get_a_strict_csp_with_a_fresh_nonce(client):
    first = client.get("/en/")["Content-Security-Policy"]
    second = client.get("/en/")["Content-Security-Policy"]
    assert "script-src 'self' 'nonce-" in first and "unsafe" not in first
    assert "frame-ancestors 'none'" in first
    assert first != second  # nonce changes per request


def test_admin_pages_get_the_admin_policy(client, make_user):
    client.force_login(make_user(email="staff@example.com", is_staff=True))
    assert "unsafe-inline" in client.get("/en/admin/password_change/")["Content-Security-Policy"]


def test_admin_login_goes_through_the_normal_sign_in(client):
    response = client.get("/en/admin/login/")
    assert response.status_code == 302
    assert response["Location"].startswith("/en/accounts/login/?next=")


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_theme_cookie_renders_the_theme_without_a_flash(client, theme):
    response = client.post("/set-theme/", {"theme": theme, "next": "/en/"})
    assert response.status_code == 302 and response["Location"] == "/en/"
    assert response.cookies["theme"]["httponly"]
    assert f'data-theme="{theme}"' in client.get("/en/").content.decode()


def test_system_theme_leaves_the_choice_to_the_device(client):
    client.post("/set-theme/", {"theme": "system", "next": "/en/"})
    assert "data-theme=" not in client.get("/en/").content.decode().split("<head>")[0]


@pytest.mark.parametrize("nxt", ["https://evil.example/", "//evil.example/"])
def test_theme_switch_is_not_an_open_redirect(client, nxt):
    assert client.post("/set-theme/", {"theme": "dark", "next": nxt})["Location"] == "/"


def test_theme_switch_needs_post(client):
    assert client.get("/set-theme/?theme=dark").status_code == 405


@pytest.mark.parametrize("path", ["/en/", "/si/", "/ta/", "/en/accounts/login/", "/si/accounts/signup/"])
def test_language_links_keep_the_query_string(client, path):
    links = {lang["code"]: lang["url"] for lang in client.get(path + "?district=kandy").context["ui_languages"]}
    tail = path[3:]
    assert links == {code: f"/{code}{tail}?district=kandy" for code in ("en", "si", "ta")}


def test_signing_out_stays_in_the_same_language(client, make_user):
    client.force_login(make_user(email="donor@example.com"))
    response = client.post("/si/accounts/logout/")
    assert response.status_code == 302 and response["Location"] == "/si/"


def test_root_opens_in_the_last_language_used(client):
    client.get("/ta/")
    response = client.get("/")
    assert response.status_code == 302 and response["Location"] == "/ta/"


def test_root_redirects_to_a_language(client):
    response = client.get("/")
    assert response.status_code == 302 and response["Location"] in {"/en/", "/si/", "/ta/"}


def test_templates_have_no_inline_styles():
    """The CSP is style-src 'self', so browsers drop style="" attributes; use a CSS class instead."""
    from pathlib import Path

    offenders = [str(p) for p in Path("templates").rglob("*.html") if 'style="' in p.read_text(encoding="utf-8")]
    assert offenders == []
