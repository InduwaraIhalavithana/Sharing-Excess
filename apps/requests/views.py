"""Requests from both sides: donors answer and complete handovers; recipients follow them and rate afterwards."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_noop
from django.views.decorators.http import require_POST, require_safe

from apps.accounts.typing import AuthedRequest
from apps.core.confirm import NOT_CONFIRMED, confirmed
from apps.core.errors import DomainError
from apps.core.redirects import safe_next
from apps.ratings.selectors import rated_request_ids, summary_for
from apps.ratings.services import rate as rate_handover
from apps.requests.models import FoodRequest
from apps.requests.selectors import actions_for, contact_for, requests_for
from apps.requests.services import change_status, respond

S = FoodRequest.Status
OPEN = [S.PENDING, S.ACCEPTED, S.COLLECTED]
TABS = {"open": OPEN, "done": [S.COMPLETED], "closed": [S.DECLINED, S.CANCELLED, S.NO_SHOW, S.EXPIRED]}


def timeline(request: FoodRequest) -> list[dict]:
    """The steps of a handover: the ones done, the one happening now, and how it ended if it ended early."""
    order: list[str] = [S.PENDING, S.ACCEPTED, S.COLLECTED, S.COMPLETED]
    if request.status in order:
        current = order.index(request.status)
        done_all = request.status == S.COMPLETED
        return [
            {"label": S(s).label, "done": i < current or done_all, "now": i == current} for i, s in enumerate(order)
        ]
    was_accepted = bool(request.responded_at) and request.status != S.DECLINED
    steps = [{"label": S.PENDING.label, "done": True, "now": False}]
    if was_accepted:
        steps.append({"label": S.ACCEPTED.label, "done": True, "now": False})
    steps.append({"label": request.get_status_display(), "done": True, "now": True, "ended": True})
    return steps


@login_required
@require_safe
def request_list(request: AuthedRequest) -> HttpResponse:
    tab = request.GET.get("tab", "open") if request.GET.get("tab") in TABS else "open"
    qs = requests_for(request.user).filter(status__in=TABS[tab]).select_related("listing__district")
    if not request.user.is_admin:
        side = request.GET.get("side", "")
        if side == "incoming":
            qs = qs.filter(listing__donor=request.user)
        elif side == "mine":
            qs = qs.filter(recipient=request.user)
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    rated = rated_request_ids(request.user, [r.pk for r in page])
    rows = [{"r": r, "mine": r.recipient_id == request.user.pk, "rated": r.pk in rated} for r in page]
    return render(
        request, "requests/list.html", {"page": page, "rows": rows, "tab": tab, "side": request.GET.get("side", "")}
    )


def _visible(request: HttpRequest, pk: int) -> FoodRequest:
    req = requests_for(request.user).filter(pk=pk).select_related("listing__district", "listing__donor").first()
    if req is None:
        raise Http404  # not yours: do not confirm that it exists
    return req


@login_required
@require_safe
def request_detail(request: AuthedRequest, pk: int) -> HttpResponse:
    req = _visible(request, pk)
    mine = req.recipient_id == request.user.pk
    other = req.listing.donor if mine else req.recipient
    return render(
        request,
        "requests/detail.html",
        {
            "req": req,
            "listing": req.listing,
            "mine": mine,
            "other": other,
            "other_rating": summary_for(other),
            "contact": contact_for(req, request.user),
            "actions": actions_for(req, request.user),
            "steps": timeline(req),
            "can_rate": req.status == S.COMPLETED
            and not rated_request_ids(request.user, [req.pk])
            and request.user.pk in (req.recipient_id, req.listing.donor_id),
        },
    )


def _back(request: HttpRequest, pk: int) -> HttpResponse:
    return HttpResponseRedirect(safe_next(request, reverse("requests:detail", args=[pk])))


@login_required
@require_POST
def answer(request: AuthedRequest, pk: int) -> HttpResponse:
    accept = request.POST.get("decision") == "accept"
    try:
        respond(request.user, pk, accept=accept, reason=request.POST.get("reason", ""))
        messages.success(
            request,
            _("Accepted. You can now see each other's contact details.")
            if accept
            else _("Declined. The food is back on offer."),
        )
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return _back(request, pk)


STEP_MESSAGES: dict[str, str] = {
    S.COLLECTED: gettext_noop("Marked as collected."),
    S.COMPLETED: gettext_noop("Handover completed. Please rate how it went."),
    S.NO_SHOW: gettext_noop("Marked as not collected. The food is back on offer."),
    S.CANCELLED: gettext_noop("Request cancelled. The food is back on offer."),
}


@login_required
@require_POST
def step(request: AuthedRequest, pk: int) -> HttpResponse:
    target = request.POST.get("status", "")
    if target in (S.NO_SHOW, S.CANCELLED) and not confirmed(request):
        messages.error(request, str(NOT_CONFIRMED))
        return _back(request, pk)
    try:
        change_status(request.user, pk, target, request.POST.get("reason", ""))
        messages.success(request, _(STEP_MESSAGES.get(target, gettext_noop("Saved."))))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return _back(request, pk)


@login_required
@require_POST
def rate(request: AuthedRequest, pk: int) -> HttpResponse:
    try:
        score = int(request.POST.get("score", "0"))
    except ValueError:
        score = 0
    try:
        rate_handover(request.user, pk, score, request.POST.get("comment", ""))
        messages.success(request, _("Thank you for rating."))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return _back(request, pk)
