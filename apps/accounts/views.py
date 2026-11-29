from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from apps.accounts.models import User
from apps.accounts.selectors import is_active_member
from apps.listings.selectors import available
from apps.organisations.models import NgoProfile
from apps.ratings.selectors import recent_for, summary_for


def profile(request: HttpRequest, pk: int) -> HttpResponse:
    """A public profile: name, role, district, ratings and current food. Never an email, phone or address."""
    person = User.objects.select_related("district").filter(pk=pk).first()
    if person is None or person.is_admin or not is_active_member(person):
        raise Http404
    ngo = NgoProfile.objects.filter(user=person, status=NgoProfile.Status.APPROVED).first()
    if ngo:
        return redirect("organisations:detail", pk=ngo.pk)
    return render(
        request,
        "accounts/profile.html",
        {
            "person": person,
            "rating": summary_for(person),
            "ratings": recent_for(person, 10),
            "listings": available().filter(donor=person).select_related("district").prefetch_related("images")[:12],
        },
    )
