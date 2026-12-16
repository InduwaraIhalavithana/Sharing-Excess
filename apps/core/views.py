import logging

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import render
from django.template import loader
from django.templatetags.static import static
from django.utils import translation
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from apps.core.redirects import safe_next

THEMES = {"light", "dark", "system"}
THEME_COOKIE = "theme"
LOW_DATA_COOKIE = "low_data"
YEAR = 60 * 60 * 24 * 365


health_log = logging.getLogger("sharing_excess.health")
# (check, exception class name) already reported, so a probe every few seconds cannot flood the log
_health_reported: set[tuple[str, str]] = set()


def _health_check(checks: dict[str, str], name: str, probe) -> None:
    """Run one probe. A failure is logged once per kind (check + exception class name, never the message, which can hold
    a connection string) and reported again only after the check has been healthy in between."""
    try:
        ok = probe()
    except Exception as exc:
        ok = False
        key = (name, type(exc).__name__)
        if key not in _health_reported:
            _health_reported.add(key)
            health_log.warning("health check failed: %s (%s)", name, key[1])
    if ok:
        _health_reported.difference_update({k for k in _health_reported if k[0] == name})
    checks[name] = "ok" if ok else "down"


def _probe_database() -> bool:
    with connection.cursor() as cur:
        cur.execute("SELECT 1")
    return True


def _probe_cache() -> bool:
    cache.set("health", "1", 5)
    return cache.get("health") == "1"


@never_cache
@require_safe
def health(request: HttpRequest) -> JsonResponse:
    """Liveness and dependencies: the database and the cache must both answer."""
    checks: dict[str, str] = {}
    _health_check(checks, "database", _probe_database)
    _health_check(checks, "cache", _probe_cache)
    ok = all(v == "ok" for v in checks.values())
    return JsonResponse({"status": "ok" if ok else "degraded", **checks}, status=200 if ok else 503)


@require_POST
def set_theme(request: HttpRequest) -> HttpResponse:
    """Remember light, dark or system in a cookie so the page is rendered in the right theme (no flash)."""
    theme = request.POST.get("theme", "system")
    htmx = request.headers.get("HX-Request")
    response = HttpResponse(status=204) if htmx else HttpResponseRedirect(safe_next(request))
    if theme in THEMES:
        response.set_cookie(
            THEME_COOKIE, theme, max_age=60 * 60 * 24 * 365, samesite="Lax", httponly=True, secure=request.is_secure()
        )
    return response


def not_found(request: HttpRequest, exception: Exception | None = None) -> HttpResponse:
    return render(request, "404.html", status=404)


PLAIN_500 = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Sharing Excess</title></head>'
    "<body><h1>Something went wrong</h1><p>The problem has been logged. Please try again in a moment.</p>"
    '<p><a href="/">Home</a></p></body></html>'
)


def _error_page_context(request: HttpRequest) -> dict:
    """Language from the address (/si/...), then the language cookie, else English; theme from its cookie. Nothing
    here reads the database, the session or a context processor, which may be what failed."""
    codes = {code for code, _name in settings.LANGUAGES}
    first = request.path.lstrip("/").split("/", 1)[0]
    lang = first if first in codes else request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME, "")
    if lang not in codes:
        lang = settings.LANGUAGE_CODE
    theme = request.COOKIES.get(THEME_COOKIE, "")
    try:
        css = static("css/app.css")  # can raise when the static manifest is missing
    except Exception:
        css = f"{settings.STATIC_URL}css/app.css"
    return {
        "lang": lang,
        "theme": theme if theme in THEMES - {"system"} else "",
        "css": css,
        "home": f"/{lang}/",
    }


def server_error(request: HttpRequest) -> HttpResponse:
    """The 500 page, in the reader's language and theme, built without the database or a tag that can fail."""
    try:
        context = _error_page_context(request)
        with translation.override(context["lang"]):
            return HttpResponse(loader.get_template("500.html").render(context), status=500)
    except Exception:
        logging.getLogger("sharing_excess.web").exception("the 500 page itself failed")
        return HttpResponse(PLAIN_500, status=500)


@require_POST
def set_low_data(request: HttpRequest) -> HttpResponse:
    """Low-data mode is kept per device (a cookie), because the data plan belongs to the phone, not the account."""
    response = HttpResponseRedirect(safe_next(request))
    if request.POST.get("low_data") == "on":
        response.set_cookie(
            LOW_DATA_COOKIE, "1", max_age=YEAR, samesite="Lax", httponly=True, secure=request.is_secure()
        )
    else:
        response.delete_cookie(LOW_DATA_COOKIE, samesite="Lax")
    return response


@require_safe
def manifest(request: HttpRequest) -> JsonResponse:
    """Web app manifest: lets phones install the site and open it without the browser bar."""
    from django.templatetags.static import static
    from django.utils.translation import gettext as _

    data = {
        "name": _("Sharing Excess"),
        "short_name": _("Sharing Excess"),
        "description": _("Free food and essentials for people who need them most in Sri Lanka, nearest first."),
        "id": "/",
        "start_url": "/?source=app",
        "scope": "/",
        "display": "standalone",
        "background_color": "#F6F8F1",
        "theme_color": "#157A55",
        "lang": getattr(request, "LANGUAGE_CODE", "en"),
        "categories": ["food", "social"],
        "icons": [
            {"src": static("img/icon-192.png"), "sizes": "192x192", "type": "image/png"},
            {"src": static("img/icon-512.png"), "sizes": "512x512", "type": "image/png"},
            {
                "src": static("img/icon-maskable-512.png"),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "maskable",
            },
        ],
    }
    response = JsonResponse(data, json_dumps_params={"ensure_ascii": False})
    response["Content-Type"] = "application/manifest+json"
    return response


@require_safe
def security_txt(request: HttpRequest) -> HttpResponse:
    """RFC 9116: how to report a security problem."""
    from datetime import timedelta

    from django.conf import settings
    from django.utils import timezone

    expires = (timezone.now() + timedelta(days=180)).strftime("%Y-%m-%dT00:00:00Z")
    contact = settings.ADMIN_EMAIL or "admin@sharingexcess.lk"
    lines = [
        f"Contact: mailto:{contact}",
        f"Expires: {expires}",
        "Preferred-Languages: en, si, ta",
        f"Canonical: {request.scheme}://{request.get_host()}/.well-known/security.txt",
    ]
    return HttpResponse("".join(line + chr(10) for line in lines), content_type="text/plain")


@require_safe
def metrics(request: HttpRequest) -> HttpResponse:
    """Prometheus scrape endpoint. Hidden (404) unless METRICS_TOKEN is set and sent as a bearer token."""
    import hmac

    from django.conf import settings
    from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

    token = settings.METRICS_TOKEN
    given = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not token or not hmac.compare_digest(given, token):
        return HttpResponse(status=404)
    return HttpResponse(generate_latest(), content_type=CONTENT_TYPE_LATEST)
