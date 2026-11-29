import contextvars
import logging
import secrets
import time
import uuid

from django.conf import settings

from apps.core.metrics import observe_request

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
            is_admin = "/admin/" in request.path
            # Live updates use a websocket to this same host only (older Safari does not count ws: as 'self').
            socket = ("wss://" if request.is_secure() else "ws://") + request.get_host()
            policy = ADMIN_POLICY if is_admin else SITE_POLICY.format(nonce=request.csp_nonce, socket=socket)
            response["Content-Security-Policy"] = policy
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(self), payment=()")
        response.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        return response
