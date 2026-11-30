from django.core.cache import cache
from django.db import connection
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import render
from django.template import loader
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

THEMES = {"light", "dark", "system"}
THEME_COOKIE = "theme"
LOW_DATA_COOKIE = "low_data"
YEAR = 60 * 60 * 24 * 365


def _back(request: HttpRequest) -> str:
    nxt = request.POST.get("next", "/")
    if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        nxt = "/"
    return nxt


@never_cache
@require_safe
def health(request: HttpRequest) -> JsonResponse:
    """Liveness and dependencies: the database and the cache must both answer."""
    checks = {}
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT 1")
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "down"
    try:
        cache.set("health", "1", 5)
        checks["cache"] = "ok" if cache.get("health") == "1" else "down"
    except Exception:
        checks["cache"] = "down"
    ok = all(v == "ok" for v in checks.values())
    return JsonResponse({"status": "ok" if ok else "degraded", **checks}, status=200 if ok else 503)


@require_POST
def set_theme(request: HttpRequest) -> HttpResponse:
    """Remember light, dark or system in a cookie so the page is rendered in the right theme (no flash)."""
    theme = request.POST.get("theme", "system")
    nxt = request.POST.get("next", "/")
    if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        nxt = "/"
    response = HttpResponse(status=204) if request.headers.get("HX-Request") else HttpResponseRedirect(nxt)
    if theme in THEMES:
        response.set_cookie(
            THEME_COOKIE, theme, max_age=60 * 60 * 24 * 365, samesite="Lax", httponly=True, secure=request.is_secure()
        )
    return response


def not_found(request: HttpRequest, exception: Exception | None = None) -> HttpResponse:
    return render(request, "404.html", status=404)


def server_error(request: HttpRequest) -> HttpResponse:
    """Rendered without the database or context processors, which may be what failed."""
    return HttpResponse(loader.get_template("500.html").render(), status=500)


@require_POST
def set_low_data(request: HttpRequest) -> HttpResponse:
    """Low-data mode is kept per device (a cookie), because the data plan belongs to the phone, not the account."""
    response = HttpResponseRedirect(_back(request))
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
