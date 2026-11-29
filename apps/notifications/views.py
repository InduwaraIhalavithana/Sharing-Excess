from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.typing import AuthedRequest
from apps.notifications import services
from apps.notifications.kinds import render as render_kind
from apps.notifications.models import Notification


@login_required
def notification_list(request: AuthedRequest) -> HttpResponse:
    page = Paginator(Notification.objects.filter(user=request.user), 25).get_page(request.GET.get("page"))
    items = [{"n": n, "text": render_kind(n.kind, n.params)} for n in page]
    return render(request, "notifications/list.html", {"page": page, "items": items})


@login_required
def bell(request: AuthedRequest) -> HttpResponse:
    """The unread count in the header, polled every minute (Phase 5 pushes it instead)."""
    return render(request, "notifications/_bell.html", {"unread": services.unread_count(request.user)})


@login_required
@require_POST
def mark_read(request: AuthedRequest, pk: int | None = None) -> HttpResponse:
    services.mark_read(request.user, pk)
    nxt = request.POST.get("next", "")
    if pk is not None and nxt.startswith("/") and not nxt.startswith("//"):
        return redirect(nxt)
    return redirect("notifications:list")


@login_required
@require_POST
def delete(request: AuthedRequest, pk: int) -> HttpResponse:
    services.delete(request.user, pk)
    return redirect("notifications:list")
