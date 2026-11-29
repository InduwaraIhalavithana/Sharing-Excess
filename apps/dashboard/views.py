from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_safe

from apps.accounts.models import User
from apps.accounts.typing import AuthedRequest
from apps.dashboard import selectors
from apps.dashboard.tours import steps_for


@login_required
@require_safe
def home(request: AuthedRequest) -> HttpResponse:
    user = request.user
    if user.is_admin:
        return redirect("admin:index")
    if request.headers.get("HX-Target") == "incoming":  # polled every 30 s (Phase 5 pushes it instead)
        return render(request, "dashboard/_incoming.html", {"waiting": selectors.donor_requests_waiting(user)})
    context: dict = {"role": user.role, "live_page": "dashboard"}
    if user.role == User.Role.DONOR:
        context.update(selectors.donor(user))
    else:
        context.update(selectors.receiver(user))
        if user.role == User.Role.NGO:
            context.update(selectors.ngo(user))
    approved = bool(context.get("profile")) and context["profile"].status == "approved"
    context["tour"] = {
        "key": f"dashboard-{user.role}",
        "steps": steps_for(user.role, approved),
        "labels": {
            "next": _("Next"),
            "back": _("Back"),
            "done": _("Done"),
            "skip": _("Skip the tour"),
            "count": _("Step {n} of {total}"),
        },
    }
    return render(request, "dashboard/home.html", context)
