from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Count, Q, Sum

from apps.events.models import CommunityEvent
from apps.events.selectors import happening_now, upcoming
from apps.geo.models import District
from apps.listings.models import ESSENTIALS, Unit
from apps.listings.selectors import available_by_district
from apps.organisations.models import NgoProfile
from apps.requests.models import FoodRequest

MEAL_UNITS = (Unit.PORTIONS, Unit.MEALS)


@dataclass(frozen=True)
class Numbers:
    listings_now: int
    districts_now: int
    meals_shared: int
    families_helped: int  # different people who received something
    essentials_shared: int
    ngos: int


def districts_for_map() -> list[District]:
    return list(District.objects.only("slug", "name", "name_si", "name_ta"))


def home_numbers() -> Numbers:
    by_district = available_by_district()
    done = FoodRequest.objects.filter(status=FoodRequest.Status.COMPLETED)
    sums = done.aggregate(
        meals=Sum("quantity", filter=Q(listing__unit__in=MEAL_UNITS)),
        essentials=Sum("quantity", filter=Q(listing__category__in=ESSENTIALS)),
        people=Count("recipient", distinct=True),
    )
    return Numbers(
        listings_now=sum(by_district.values()),
        districts_now=len(by_district),
        meals_shared=int(sums["meals"] or 0),
        families_helped=int(sums["people"] or 0),
        essentials_shared=int(sums["essentials"] or Decimal(0)),
        ngos=NgoProfile.objects.filter(status=NgoProfile.Status.APPROVED, user__is_active=True).count(),
    )


def featured_event() -> CommunityEvent | None:
    """The event to show on the home page: one happening now, otherwise the next one."""
    now = happening_now().select_related("owner__ngo_profile").annotate(going=Count("signups")).first()
    return now or upcoming().select_related("owner__ngo_profile").first()
