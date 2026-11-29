from django.db.models import Q
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe

from apps.events.selectors import upcoming
from apps.geo.models import District
from apps.organisations import selectors
from apps.organisations.models import NgoProfile
from apps.ratings.selectors import recent_for, summary_for


@require_safe
def ngo_list(request: HttpRequest) -> HttpResponse:
    district = District.objects.filter(slug=request.GET.get("district", "")).first()
    qs = selectors.ngo_directory(district.pk if district else None)
    query = request.GET.get("q", "").strip()[:80]
    if query:
        qs = qs.filter(Q(org_name__icontains=query) | Q(description__icontains=query))
    return render(
        request,
        "organisations/list.html",
        {
            "ngos": qs,
            "district": district,
            "query": query,
            "districts": District.objects.only("slug", "name", "name_si", "name_ta"),
        },
    )


@require_safe
def ngo_detail(request: HttpRequest, pk: int) -> HttpResponse:
    profile = selectors.ngo_directory().filter(pk=pk).first()
    if profile is None or profile.status != NgoProfile.Status.APPROVED:
        raise Http404
    return render(
        request,
        "organisations/detail.html",
        {
            "ngo": profile,
            "events": upcoming().filter(owner=profile.user)[:12],
            "rating": summary_for(profile.user),
            "ratings": recent_for(profile.user, 6),
        },
    )
