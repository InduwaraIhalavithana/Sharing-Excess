from dataclasses import dataclass
from typing import Any

from django.db.models import Avg, Count, QuerySet

from apps.ratings.models import Rating


@dataclass(frozen=True)
class Summary:
    average: float | None
    count: int


def summary_for(user: Any) -> Summary:
    row = Rating.objects.filter(ratee=user).aggregate(avg=Avg("score"), n=Count("pk"))
    return Summary(round(row["avg"], 1) if row["avg"] is not None else None, row["n"])


def recent_for(user: Any, limit: int = 20) -> QuerySet[Rating]:
    return Rating.objects.filter(ratee=user).select_related("rater")[:limit]


def rated_request_ids(user: Any, request_ids: list[int]) -> set[int]:
    return set(Rating.objects.filter(rater=user, request_id__in=request_ids).values_list("request_id", flat=True))
