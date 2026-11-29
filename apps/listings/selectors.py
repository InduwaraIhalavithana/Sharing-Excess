"""Reading listings: the public feed, ranked nearest first (Strategy pattern).

- `DistanceRanking`: the visitor shared a location, so order by distance from each listing's public point.
- `DistrictRanking`: otherwise own (or chosen) district, then neighbouring districts, then the rest.
Within each group the food that expires first comes first. Expired, closed and fully requested food never shows.
"""

import unicodedata
from datetime import datetime
from typing import Protocol

from django.contrib.gis.db.models.functions import Distance
from django.contrib.postgres.search import SearchQuery
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from django.db.models import Case, Count, IntegerField, QuerySet, Value, When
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
    category: str | list[str] | None = None,
    query: str = "",
    fulfilment: str | None = None,
    district: District | None = None,
    now: datetime | None = None,
) -> QuerySet[Listing]:
    qs = available(now).select_related("district", "donor").prefetch_related("images")
    if category:
        qs = qs.filter(category__in=[category] if isinstance(category, str) else category)
    if query.strip():
        # Whole words and prefixes ("bre" finds "bread"), in any of the three languages.
        terms = " & ".join(f"{word}:*" for word in _words(query))
        if terms:
            qs = qs.filter(search_vector=SearchQuery(terms, search_type="raw", config="simple"))
    if fulfilment:
        qs = qs.filter(fulfilment__in=[fulfilment, "both"] if fulfilment != "both" else ["both"])
    if district:
        qs = qs.filter(district=district)
    return ranking.apply(qs)


def ranking_for(*, point: Point | None, district: District | None, radius_km: float | None = None) -> Ranking:
    return DistanceRanking(point, radius_km) if point is not None else DistrictRanking(district)


def _words(text: str) -> list[str]:
    """Search words with tsquery syntax characters removed, so typed text can never break the query."""
    # Keep letters, digits and combining marks (Sinhala and Tamil vowel signs are marks, not letters).
    cleaned = "".join(ch if unicodedata.category(ch)[0] in "LMN" else " " for ch in text)
    return [w for w in cleaned.split() if w][:8]


def public_listing(pk: int, viewer=None) -> Listing | None:
    """A listing as anyone may see it. Closed listings are only for their donor and the admin."""
    listing = (
        Listing.objects.select_related("district", "donor").prefetch_related("images").filter(pk=pk).first()
    )
    if listing is None:
        return None
    if listing.status == Listing.Status.CLOSED:
        owner = viewer is not None and getattr(viewer, "pk", None) == listing.donor_id
        if not (owner or getattr(viewer, "is_admin", False)):
            return None
    return listing


def just_shared(limit: int = 5) -> QuerySet[Listing]:
    return available().select_related("district").order_by("-created_at")[:limit]


def available_by_district() -> dict[str, int]:
    """How many listings are available now in each district, keyed by district slug (for the home map)."""
    rows = available().values("district__slug").annotate(n=Count("pk"))
    return {row["district__slug"]: row["n"] for row in rows}
