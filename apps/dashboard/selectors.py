"""What each role sees on its dashboard."""

from decimal import Decimal
from typing import Any

from django.db.models import Case, IntegerField, Q, QuerySet, Sum, Value, When

from apps.events.models import CommunityEvent
from apps.events.selectors import upcoming
from apps.listings.models import Listing, Unit
from apps.listings.selectors import DistrictRanking, feed
from apps.organisations.models import NgoProfile
from apps.ratings.selectors import rated_request_ids, summary_for
from apps.requests.models import FoodRequest

S = FoodRequest.Status
MEAL_UNITS = (Unit.PORTIONS, Unit.MEALS)


def _shared(qs: QuerySet[FoodRequest]) -> dict[str, int]:
    sums = qs.filter(status=S.COMPLETED).aggregate(
        meals=Sum("quantity", filter=Q(listing__unit__in=MEAL_UNITS)),
        kg=Sum("quantity", filter=Q(listing__unit=Unit.KG)),
        g=Sum("quantity", filter=Q(listing__unit=Unit.G)),
    )
    kg = (sums["kg"] or Decimal(0)) + (sums["g"] or Decimal(0)) / 1000
    return {"meals": int(sums["meals"] or 0), "kg": int(kg)}


def donor_requests_waiting(user: Any) -> QuerySet[FoodRequest]:
    return (
        FoodRequest.objects.filter(listing__donor=user, status=S.PENDING)
        .select_related("listing", "recipient")
        .order_by("created_at")
    )


def donor(user: Any) -> dict[str, Any]:
    mine = Listing.objects.filter(donor=user).select_related("district").prefetch_related("images")
    live_first = Case(
        When(status=Listing.Status.ACTIVE, then=Value(0)),
        When(status=Listing.Status.SOLD_OUT, then=Value(1)),
        default=Value(2),
        output_field=IntegerField(),
    )
    requests = FoodRequest.objects.filter(listing__donor=user)
    return {
        "listings": mine.annotate(order=live_first).order_by("order", "-created_at")[:12],
        "live": mine.filter(status=Listing.Status.ACTIVE).count(),
        "waiting": donor_requests_waiting(user),
        "handovers": requests.filter(status__in=[S.ACCEPTED, S.COLLECTED]).select_related("listing", "recipient"),
        "shared": _shared(requests),
        "rating": summary_for(user),
    }


def receiver(user: Any) -> dict[str, Any]:
    mine = FoodRequest.objects.filter(recipient=user).select_related("listing__district", "listing__donor")
    completed = list(mine.filter(status=S.COMPLETED).order_by("-completed_at")[:10])
    rated = rated_request_ids(user, [r.pk for r in completed])
    return {
        "open": mine.filter(status__in=[S.PENDING, S.ACCEPTED, S.COLLECTED]).order_by("-created_at"),
        "to_rate": [r for r in completed if r.pk not in rated],
        "received": _shared(mine),
        "rating": summary_for(user),
        "nearby": feed(DistrictRanking(user.district))[:6],
    }


def ngo(user: Any) -> dict[str, Any]:
    profile = NgoProfile.objects.filter(user=user).first()
    return {
        "profile": profile,
        "events": upcoming().filter(owner=user)[:6],
        "past_events": CommunityEvent.objects.filter(owner=user).count(),
    }
