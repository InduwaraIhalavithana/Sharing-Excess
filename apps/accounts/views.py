from django.conf import settings as django_settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_safe

from apps.accounts.models import User
from apps.accounts.selectors import is_active_member
from apps.accounts.services import update_alerts, update_profile
from apps.accounts.settings_forms import AlertsForm, ProfileForm
from apps.accounts.typing import AuthedRequest
from apps.core.errors import DomainError
from apps.listings.selectors import available
from apps.organisations.models import NgoProfile
from apps.privacy.services import set_consent
from apps.ratings.selectors import recent_for, summary_for


@require_safe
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


@login_required
def settings_page(request: AuthedRequest) -> HttpResponse:
    user = request.user
    profile = ProfileForm(
        request.POST if request.POST.get("section") == "profile" else None,
        request.FILES if request.POST.get("section") == "profile" else None,
        initial={"name": user.name, "phone": user.phone, "district": user.district_id, "language": user.language},
        prefix="p",
    )
    alerts = AlertsForm(
        request.POST if request.POST.get("section") == "alerts" else None,
        initial={
            "alert_districts": list(user.alert_districts.values_list("pk", flat=True)),
            "alert_categories": user.alert_categories,
            "alert_radius_km": user.alert_radius_km or "",
            "alert_email": user.alert_email,
        },
        prefix="a",
    )
    if request.method == "POST":
        if profile.is_bound and profile.is_valid():
            try:
                d = profile.cleaned_data
                update_profile(
                    user,
                    name=d["name"],
                    phone=d["phone"],
                    district=d["district"],
                    language=d["language"],
                    avatar=d.get("avatar"),
                    remove_avatar=d.get("remove_avatar", False),
                )
            except DomainError as exc:
                profile.add_error(None, str(exc.message))
            else:
                messages.success(request, _("Profile saved."))
                return redirect("settings")
        if alerts.is_bound and alerts.is_valid():
            d = alerts.cleaned_data
            if d["alert_email"] != user.alert_email:
                set_consent(user, "email_alerts", d["alert_email"])  # the choice is recorded as a consent (PDPA)
            update_alerts(
                user,
                districts=d["alert_districts"],
                categories=d["alert_categories"],
                radius_km=d["alert_radius_km"],
                email=d["alert_email"],
            )
            messages.success(request, _("Alert choices saved."))
            return redirect("settings")
    return render(
        request,
        "accounts/settings.html",
        {"profile": profile, "alerts": alerts, "vapid_public_key": django_settings.VAPID_PUBLIC_KEY},
    )
