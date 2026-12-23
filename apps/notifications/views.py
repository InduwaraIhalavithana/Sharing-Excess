import hashlib
import json
import logging
import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST, require_safe

from apps.accounts.typing import AuthedRequest
from apps.core.confirm import NOT_CONFIRMED, confirmed
from apps.core.redirects import safe_next
from apps.core.safe_input import has_nul
from apps.notifications import services
from apps.notifications.kinds import render as render_kind
from apps.notifications.models import Notification, PushSubscription
from apps.privacy.services import set_consent

log = logging.getLogger("sharing_excess.web")


@login_required
@require_safe
def notification_list(request: AuthedRequest) -> HttpResponse:
    page = Paginator(Notification.objects.filter(user=request.user), 25).get_page(request.GET.get("page"))
    items = [{"n": n, "text": render_kind(n.kind, n.params)} for n in page]
    return render(request, "notifications/list.html", {"page": page, "items": items})


@login_required
@require_safe
def bell(request: AuthedRequest) -> HttpResponse:
    """The unread count in the header, polled every minute (Phase 5 pushes it instead)."""
    return render(request, "notifications/_bell.html", {"unread": services.unread_count(request.user)})


@login_required
@require_POST
def mark_read(request: AuthedRequest, pk: int | None = None) -> HttpResponse:
    services.mark_read(request.user, pk)
    inbox = reverse("notifications:list")
    return HttpResponseRedirect(inbox if pk is None else safe_next(request, inbox))


@login_required
@require_POST
def delete(request: AuthedRequest, pk: int) -> HttpResponse:
    if not confirmed(request):
        messages.error(request, str(NOT_CONFIRMED))
        return redirect("notifications:list")
    services.delete(request.user, pk)
    return redirect("notifications:list")


@login_required
@require_POST
def push_subscribe(request: AuthedRequest) -> HttpResponse:
    """Save this browser's push subscription (sent by app.js after the person allows notifications)."""
    try:
        data = json.loads(request.body or b"{}")
        endpoint, keys = data["endpoint"], data["keys"]
    except (ValueError, KeyError, TypeError):
        return JsonResponse({"ok": False}, status=400)
    if not isinstance(keys, dict) or not all(isinstance(keys.get(k, ""), str) for k in ("p256dh", "auth")):
        return JsonResponse({"ok": False}, status=400)
    if any(has_nul(keys.get(k, "")) for k in ("p256dh", "auth")):  # PostgreSQL cannot store a NUL byte
        return JsonResponse({"ok": False}, status=400)
    if not services.is_push_endpoint(endpoint):
        # Only the host name is logged, so a browser we should add is noticed. It came from the user, so nothing but
        # host-name characters is kept (the two replace calls are the form CodeQL recognises).
        host = str(endpoint).removeprefix("https://").split("/")[0].split("@")[-1].lower()
        host = re.sub(r"[^a-z0-9.-]", "", host)[:60].replace("\r", "").replace("\n", "")
        log.warning("push service refused", extra={"host": host})
        return JsonResponse({"ok": False}, status=400)
    PushSubscription.objects.update_or_create(
        endpoint=endpoint,
        defaults={
            "user": request.user,
            "p256dh": keys.get("p256dh", "")[:200],
            "auth": keys.get("auth", "")[:100],
            "user_agent": request.headers.get("User-Agent", "")[:300],
        },
    )
    request.user.alert_push = True
    request.user.save(update_fields=["alert_push"])
    set_consent(request.user, "push", True)
    return JsonResponse({"ok": True})


@login_required
@require_POST
def push_unsubscribe(request: AuthedRequest) -> HttpResponse:
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        data = None
    endpoint = data.get("endpoint", "") if isinstance(data, dict) else ""
    if not isinstance(endpoint, str) or has_nul(endpoint):
        endpoint = ""
    PushSubscription.objects.filter(user=request.user, endpoint=endpoint).delete()
    if not PushSubscription.objects.filter(user=request.user).exists():
        request.user.alert_push = False
        request.user.save(update_fields=["alert_push"])
    return JsonResponse({"ok": True})


@require_safe
def service_worker(request: HttpRequest) -> HttpResponse:
    """Served from the site root so it may handle pushes for every page."""
    from django.conf import settings
    from django.templatetags.static import static

    files = [
        "css/app.css",
        "js/app.js",
        "js/vendor/htmx.min.js",
        "js/vendor/htmx-ext-ws.js",
        "js/vendor/alpine-csp.min.js",
        "fonts/noto-sans-latin-wght-normal.woff2",
        "img/icon-192.png",
        "img/logo.png",
    ]
    static_urls = [static(f) for f in files]
    context = {
        # Production file names carry a content hash, so the cache name changes whenever a file does.
        "version": hashlib.sha256("".join(static_urls).encode()).hexdigest()[:12],
        "static_urls": static_urls,
        # In development the file names never change, so caching them would hide your edits.
        "cache_static": not settings.DEBUG,
    }
    response = render(request, "notifications/sw.js", context, content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"
    return response
