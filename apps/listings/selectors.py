"""Reading listings: the public feed, ranked nearest first (Strategy pattern).

- `DistanceRanking`: the visitor shared a location, so order by distance from each listing's public point.
- `DistrictRanking`: otherwise own (or chosen) district, then neighbouring districts, then the rest.
Within each group the food that expires first comes first. Expired, closed and fully requested food never shows.
"""

from datetime import datetime
from typing import Protocol

from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from django.db.models import Case, IntegerField, QuerySet, Value, When
from django.utils import timezone

from apps.geo.models import District
from apps.listings.models import Listing

SAME, NEIGHBOUR, ELSEWHERE = 0, 1, 2


class Ranking(Protocol):
    def apply(self, qs: QuerySet[Listing]) -> QuerySet[Listing]: ...


class DistrictRanking:
    def __init__(self, district: District | None):
        self.district = district

    def apply(self, qs: QuerySet[Listing]) -> QuerySet[Listing]:
        if self.district is None:
            return qs.annotate(tier=Value(ELSEWHERE, IntegerField())).order_by("expires_at", "pk")
        neighbours = list(self.district.neighbours.values_list("pk", flat=True))
        tier = Case(
            When(district_id=self.district.pk, then=Value(SAME)),
            When(district_id__in=neighbours, then=Value(NEIGHBOUR)),
            default=Value(ELSEWHERE),
            output_field=IntegerField(),
        )
        return qs.annotate(tier=tier).order_by("tier", "expires_at", "pk")


class DistanceRanking:
    def __init__(self, point: Point, radius_km: float | None = None):
        self.point = point
        self.radius_km = radius_km

    def apply(self, qs: QuerySet[Listing]) -> QuerySet[Listing]:
        qs = qs.filter(public_point__isnull=False)
        if self.radius_km:
            qs = qs.filter(public_point__distance_lte=(self.point, D(km=self.radius_km)))
        return qs.annotate(distance=Distance("public_point", self.point)).order_by("distance", "expires_at", "pk")


def available(now: datetime | None = None) -> QuerySet[Listing]:
    return Listing.objects.filter(
        status=Listing.Status.ACTIVE, expires_at__gt=now or timezone.now(), quantity_available__gt=0
    )


def feed(
    ranking: Ranking,
    *,
    category: str | None = None,
    fulfilment: str | None = None,
    district: District | None = None,
    now: datetime | None = None,
) -> QuerySet[Listing]:
    qs = available(now).select_related("district", "donor").prefetch_related("images")
    if category:
        qs = qs.filter(category=category)
    if fulfilment:
        qs = qs.filter(fulfilment__in=[fulfilment, "both"] if fulfilment != "both" else ["both"])
    if district:
        qs = qs.filter(district=district)
    return ranking.apply(qs)


def ranking_for(*, point: Point | None, district: District | None, radius_km: float | None = None) -> Ranking:
    return DistanceRanking(point, radius_km) if point is not None else DistrictRanking(district)
