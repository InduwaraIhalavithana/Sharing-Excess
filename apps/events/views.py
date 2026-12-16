from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from apps.accounts.typing import AuthedRequest
from apps.core.confirm import NOT_CONFIRMED, confirmed
from apps.core.errors import DomainError
from apps.core.ratelimit import allow, client_ip
from apps.events import selectors, services
from apps.events.forms import EventForm
from apps.events.models import CommunityEvent, EventSignup
from apps.geo.models import District
from apps.organisations.selectors import is_approved_ngo


@require_safe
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


@require_safe
def event_detail(request: HttpRequest, pk: int) -> HttpResponse:
    event = (
        CommunityEvent.objects.select_related("district", "owner__ngo_profile")
        .prefetch_related("images")
        .filter(pk=pk)
        .first()
    )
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
        services.subscribe(request.POST.get("email", ""), request.LANGUAGE_CODE)
        # The same words whether or not the address is already on the list, so the page does not tell who is.
        messages.success(
            request,
            _(
                "Check your email and open the link to confirm. If this address already gets event emails, "
                "there is nothing more to do."
            ),
        )
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return redirect("events:list")


@require_http_methods(["GET", "HEAD", "POST"])
def confirm(request: HttpRequest) -> HttpResponse:
    """The link in the confirmation email. Opening it changes nothing, because mail scanners open links; the
    button does."""
    subscriber = services.pending_confirmation(request.GET.get("t", ""))
    if subscriber is None:
        messages.error(request, _("That link has expired or is not valid. Subscribe again to get a new one."))
        return redirect("events:list")
    if request.method == "POST":
        services.confirm(subscriber)
        messages.success(request, _("Confirmed. We will email you when an NGO publishes a new event."))
        return redirect("events:list")
    return render(request, "events/confirm.html", {"subscriber": subscriber})


# ---------- Approved NGOs: create, edit, cancel, attendees ----------


@login_required
def create(request: AuthedRequest) -> HttpResponse:
    form = EventForm(request.POST or None, request.FILES or None, initial={"district": request.user.district_id})
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():  # a rejected photo publishes nothing
                event = services.create_event(request.user, form.to_input())
                if form.cleaned_data.get("photos"):
                    services.add_images(request.user, event.pk, form.cleaned_data["photos"])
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
    form = EventForm(request.POST or None, request.FILES or None, initial=EventForm.initial_from(event))
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():  # a rejected photo changes nothing
                services.update_event(request.user, pk, form.to_input())
                if form.cleaned_data.get("photos"):
                    services.add_images(request.user, pk, form.cleaned_data["photos"])
        except DomainError as exc:
            form.add_error(None, str(exc.message))
        else:
            messages.success(request, _("Saved."))
            return redirect("events:detail", pk=pk)
    images = event.images.all()  # type: ignore[attr-defined]
    return render(request, "events/form.html", {"form": form, "event": event, "images": images})


@login_required
@require_POST
def remove_photo(request: AuthedRequest, pk: int, image_id: int) -> HttpResponse:
    try:
        services.remove_image(request.user, image_id)
        messages.success(request, _("Photo removed."))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return redirect("events:edit", pk=pk)


@login_required
@require_POST
def cancel(request: AuthedRequest, pk: int) -> HttpResponse:
    _own_event(request, pk)
    if not confirmed(request):
        messages.error(request, str(NOT_CONFIRMED))
        return redirect("events:edit", pk=pk)
    services.cancel_event(request.user, pk)
    messages.success(request, _("Event cancelled. Everyone who joined has been told."))
    return redirect("events:detail", pk=pk)


@login_required
@require_safe
def attendees(request: AuthedRequest, pk: int) -> HttpResponse:
    event = _own_event(request, pk)
    return render(request, "events/attendees.html", {"event": event, "signups": selectors.attendees(event)})


@require_http_methods(["GET", "HEAD", "POST"])
def unsubscribe(request: HttpRequest) -> HttpResponse:
    """The link at the bottom of every event email. Signed, so nobody can unsubscribe someone else. Opening it
    changes nothing, because mail scanners and link previews open links; the button does."""
    try:
        email = signing.loads(request.GET.get("t", ""), salt="event-unsubscribe", max_age=60 * 60 * 24 * 365)
    except signing.BadSignature:
        raise Http404 from None
    if request.method == "POST":
        services.unsubscribe(email)
        messages.success(request, _("You will no longer get event emails."))
        return redirect("events:list")
    return render(request, "events/unsubscribe.html", {"email": email})
