from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.accounts.typing import AuthedRequest
from apps.core.errors import DomainError
from apps.core.ratelimit import allow, client_ip
from apps.events import selectors, services
from apps.events.forms import EventForm
from apps.events.models import CommunityEvent, EventSignup
from apps.geo.models import District
from apps.organisations.selectors import is_approved_ngo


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
def join(request: AuthedRequest, pk: int) -> HttpResponse:
    try:
        services.join_event(request.user, pk)
        messages.success(request, _("You have joined. See you there!"))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return redirect("events:detail", pk=pk)


@login_required
@require_POST
def leave(request: AuthedRequest, pk: int) -> HttpResponse:
    services.leave_event(request.user, pk)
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


# ---------- Approved NGOs: create, edit, cancel, attendees ----------


@login_required
def create(request: AuthedRequest) -> HttpResponse:
    form = EventForm(request.POST or None, initial={"district": request.user.district_id})
    if request.method == "POST" and form.is_valid():
        try:
            event = services.create_event(request.user, form.to_input())
        except DomainError as exc:
            form.add_error(None, str(exc.message))
        else:
            messages.success(request, _("Your event is published."))
            return redirect("events:detail", pk=event.pk)
    elif request.method == "GET" and not is_approved_ngo(request.user):
        messages.error(request, _("Only approved NGOs can publish events."))
        return redirect("dashboard:home")
    return render(request, "events/form.html", {"form": form, "event": None})


def _own_event(request: AuthedRequest, pk: int) -> CommunityEvent:
    event = CommunityEvent.objects.filter(pk=pk, owner=request.user).first()
    if event is None:
        raise Http404
    return event


@login_required
def edit(request: AuthedRequest, pk: int) -> HttpResponse:
    event = _own_event(request, pk)
    form = EventForm(request.POST or None, initial=EventForm.initial_from(event))
    if request.method == "POST" and form.is_valid():
        try:
            services.update_event(request.user, pk, form.to_input())
        except DomainError as exc:
            form.add_error(None, str(exc.message))
        else:
            messages.success(request, _("Saved."))
            return redirect("events:detail", pk=pk)
    return render(request, "events/form.html", {"form": form, "event": event})


@login_required
@require_POST
def cancel(request: AuthedRequest, pk: int) -> HttpResponse:
    _own_event(request, pk)
    services.cancel_event(request.user, pk)
    messages.success(request, _("Event cancelled. Everyone who joined has been told."))
    return redirect("events:detail", pk=pk)


@login_required
def attendees(request: AuthedRequest, pk: int) -> HttpResponse:
    event = _own_event(request, pk)
    return render(request, "events/attendees.html", {"event": event, "signups": selectors.attendees(event)})
