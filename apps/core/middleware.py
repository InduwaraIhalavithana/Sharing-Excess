import contextvars
import logging
import secrets
import time
import uuid

from django.conf import settings
from django.http import HttpResponseBadRequest

from apps.core.metrics import observe_request
from apps.core.safe_input import has_nul

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")
log = logging.getLogger("sharing_excess.request")

SITE_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'nonce-{nonce}'; "
    "style-src 'self'; "
    "img-src 'self' data: blob: https://tile.openstreetmap.org https://*.tile.openstreetmap.org; "
    "font-src 'self'; "
    "connect-src 'self' {socket}; "
    "manifest-src 'self'; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'none'; object-src 'none'"
)
# Django admin (Unfold) uses inline styles and a standard Alpine build, so its pages get a looser policy.
ADMIN_POLICY = (
    "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; base-uri 'self'; form-action 'self'; "
    "frame-ancestors 'none'; object-src 'none'"
)


def is_admin_path(path: str) -> bool:
    """The admin is /admin/ or /<language>/admin/. A public path that only contains "/admin/" further in
    (such as /en/x/admin/) is not the admin and gets the strict policy."""
    parts = path.split("/", 3)  # ["", first, second, rest]
    first = parts[1] if len(parts) > 1 else ""
    if first == "admin":
        return True
    return first in {code for code, _name in settings.LANGUAGES} and len(parts) > 2 and parts[2] == "admin"


class NullByteMiddleware:
    """A NUL byte in the address, the query string or a submitted form cannot be stored by PostgreSQL and used to end
    in a 500 on whichever view read it first. One check here answers 400 for all of them."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if has_nul(request.path_info) or self._query_has_nul(request.GET) or self._query_has_nul(request.POST):
            return HttpResponseBadRequest("Bad request")
        return self.get_response(request)

    @staticmethod
    def _query_has_nul(params) -> bool:
        return any(has_nul(key, *values) for key, values in params.lists())


class RequestIdMiddleware:
    """Give every request an id (kept from X-Request-ID if a proxy sent one) and log one line per request."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        rid = request.headers.get("X-Request-ID", "")[:64] or uuid.uuid4().hex
        token = request_id_var.set(rid)
        request.request_id = rid
        start = time.perf_counter()
        try:
            response = self.get_response(request)
        finally:
            request_id_var.reset(token)
        response["X-Request-ID"] = rid
        match = getattr(request, "resolver_match", None)
        route = match.view_name if match and match.view_name else "unmatched"
        observe_request(request.method or "GET", route, response.status_code, time.perf_counter() - start)
        if request.path != "/health/":
            log.info(
                "request",
                extra={
                    "request_id": rid,
                    "method": request.method,
                    "path": request.path,
                    "status": response.status_code,
                    "ms": round((time.perf_counter() - start) * 1000, 1),
                },
            )
        return response


class RememberLanguageMiddleware:
    """Remember the language of the last page visited, so links without a language (like "/") open in it."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        lang = getattr(request, "LANGUAGE_CODE", None)
        prefixed = any(request.path_info.startswith(f"/{code}/") for code, _name in settings.LANGUAGES)
        if lang and prefixed and request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME) != lang:
            response.set_cookie(
                settings.LANGUAGE_COOKIE_NAME,
                lang,
                max_age=60 * 60 * 24 * 365,
                samesite="Lax",
                httponly=True,
                secure=request.is_secure(),
            )
        return response


class ContentSecurityPolicyMiddleware:
    """Strict CSP with a per-request nonce for the few inline scripts the site needs (none in normal pages)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.csp_nonce = secrets.token_urlsafe(16)
        response = self.get_response(request)
        if "Content-Security-Policy" not in response:
            is_admin = is_admin_path(request.path)
            # Live updates use a websocket to this same host only (older Safari does not count ws: as 'self').
            socket = ("wss://" if request.is_secure() else "ws://") + request.get_host()
            policy = ADMIN_POLICY if is_admin else SITE_POLICY.format(nonce=request.csp_nonce, socket=socket)
            response["Content-Security-Policy"] = policy
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(self), payment=()")
        response.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        return response
