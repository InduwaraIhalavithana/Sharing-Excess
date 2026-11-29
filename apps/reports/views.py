from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.core.errors import DomainError
from apps.core.ratelimit import allow, client_ip
from apps.reports.services import file_report


@require_POST
def report(request: HttpRequest) -> HttpResponse:
    """Anyone can report; ten reports an hour per person (or per address when signed out)."""
    nxt = request.POST.get("next", "/")
    if not nxt.startswith("/") or nxt.startswith("//"):
        nxt = "/"
    if request.POST.get("website"):  # honeypot
        return redirect(nxt)
    who = f"u{request.user.pk}" if request.user.is_authenticated else client_ip(request)
    if not allow(f"report:{who}", 10, 3600):
        messages.error(request, _("Too many reports. Please try again in an hour."))
        return redirect(nxt)
    try:
        target_id = int(request.POST.get("target_id", "0"))
        _report, created = file_report(
            request.user, request.POST.get("target_type", ""), target_id, request.POST.get("reason", "")
        )
        messages.success(
            request,
            _("Thank you. The admin will look into it.")
            if created
            else _("You have already reported this; the admin is looking at it."),
        )
    except ValueError:
        messages.error(request, _("Choose what you are reporting."))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return redirect(nxt)
