from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.errors import DomainError
from apps.core.ratelimit import allow, client_ip
from apps.events import selectors, services
from apps.events.models import CommunityEvent, EventSignup
from apps.geo.models import District


def event_list(request: HttpRequest) -> HttpResponse:
    qs = selectors.upcoming()
    district = District.objects.filter(slug=request.GET.get("district", "")).first()
    kind = request.GET.get("type", "")
    if district:
        qs = qs.filter(district=district)
    if kind in CommunityEvent.Type.values:
        qs = qs.filter(type=kind)
    page = Paginator(qs, 18).get_page(request.GET.get("page"))
    return render(
        request,
        "events/list.html",
        {
            "page": page,
            "happening": selectors.happening_now()[:3],
            "district": district,
            "kind": kind,
            "districts": District.objects.only("slug", "name", "name_si", "name_ta"),
            "types": CommunityEvent.Type.choices,
        },
    )


def event_detail(request: HttpRequest, pk: int) -> HttpResponse:
    event = CommunityEvent.objects.select_related("district", "owner__ngo_profile").filter(pk=pk).first()
    if event is None:
        raise Http404
    joined = request.user.is_authenticated and EventSignup.objects.filter(event=event, user=request.user).exists()
    return render(
        request,
        "events/detail.html",
        {
            "event": event,
            "joined": joined,
            "going": event.signups.count(),  # type: ignore[attr-defined]
            "places_left": selectors.places_left(event),
            "ended": event.has_ended(),
            "is_owner": request.user.is_authenticated and event.owner_id == request.user.pk,
            "others": selectors.upcoming().exclude(pk=event.pk).select_related("owner__ngo_profile")[:4],
            "filled": min(100, round(100 * event.signups.count() / event.capacity)) if event.capacity else None,  # type: ignore[attr-defined]
        },
    )


@login_required
@require_POST
def join(request: HttpRequest, pk: int) -> HttpResponse:
    try:
        services.join_event(request.user, pk)  # type: ignore[arg-type]
        messages.success(request, _("You have joined. See you there!"))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return redirect("events:detail", pk=pk)


@login_required
@require_POST
def leave(request: HttpRequest, pk: int) -> HttpResponse:
    services.leave_event(request.user, pk)  # type: ignore[arg-type]
    messages.success(request, _("You have left this event."))
    return redirect("events:detail", pk=pk)


@require_POST
def subscribe(request: HttpRequest) -> HttpResponse:
    if request.POST.get("website"):  # a field people never see: only bots fill it in
        return redirect("events:list")
    if not allow(f"subscribe:{client_ip(request)}", 5, 3600):
        messages.error(request, _("Too many attempts. Please try again in an hour."))
        return redirect("events:list")
    try:
        services.subscribe(request.POST.get("email", ""))
        messages.success(request, _("Subscribed. We will email you when an NGO publishes a new event."))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return redirect("events:list")
