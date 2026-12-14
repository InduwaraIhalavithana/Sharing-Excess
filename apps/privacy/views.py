from datetime import timedelta
from pathlib import Path

from allauth.account.decorators import reauthentication_required
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST, require_safe

from apps.accounts.typing import AuthedRequest
from apps.core.errors import DomainError
from apps.privacy import services
from apps.privacy.models import Consent, DataExport


@login_required
@require_safe
def privacy_page(request: AuthedRequest) -> HttpResponse:
    consents = services.current_consents(request.user)
    # With no recorded choice yet, show what is actually happening (email alerts are on from sign-up).
    defaults = {"email_alerts": request.user.alert_email, "push": request.user.alert_push, "location": False}
    rows = []
    for value, label in Consent.Purpose.choices:
        consent = consents.get(value)
        on = consent.granted if consent else defaults[value]
        rows.append({"purpose": value, "label": label, "consent": consent, "on": on})
    exports = DataExport.objects.filter(user=request.user, created_at__gte=timezone.now() - timedelta(days=2))[:1]
    return render(request, "privacy/home.html", {"rows": rows, "exports": exports})


@login_required
@require_POST
def consent(request: AuthedRequest) -> HttpResponse:
    try:
        services.set_consent(request.user, request.POST.get("purpose", ""), request.POST.get("granted") == "yes")
        messages.success(request, _("Your choice is saved."))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return redirect("privacy:home")


@login_required
@require_POST
def use_location(request: AuthedRequest) -> HttpResponse:
    """Sent by the "Use my location" button. Only pressing it is consent: a link with a place in it is not, so
    opening a page never records anything. A withdrawn choice stays withdrawn."""
    if services.latest_consent(request.user, "location") is None:
        services.set_consent(request.user, "location", True)
    return HttpResponse(status=204)


@login_required
@require_POST
@reauthentication_required
def request_export(request: AuthedRequest) -> HttpResponse:
    services.request_export(request.user)
    messages.success(
        request,
        _("Your file is being prepared. You will get a notification when it is ready, usually within a minute."),
    )
    return redirect("privacy:home")


@login_required
@require_safe
def download_export(request: AuthedRequest, token: str) -> FileResponse:
    export = DataExport.objects.filter(token=token, user=request.user, status=DataExport.Status.READY).first()
    if export is None or (export.expires_at and export.expires_at < timezone.now()) or not Path(export.path).exists():
        raise Http404
    stamp = timezone.localtime(export.ready_at).strftime("%Y-%m-%d") if export.ready_at else "export"
    response = FileResponse(
        open(export.path, "rb"),  # noqa: SIM115  FileResponse closes it
        as_attachment=True,
        filename=f"sharing-excess-my-data-{stamp}.json",
        content_type="application/json",
    )
    response["Cache-Control"] = "no-store"
    return response


@login_required
@reauthentication_required
def delete_account(request: AuthedRequest) -> HttpResponse:
    error = ""
    if request.method == "POST":
        if request.POST.get("confirm", "").strip().lower() != request.user.email.lower():
            error = _("Type your email address exactly to confirm.")
        else:
            try:
                services.erase_account(request.user)
            except DomainError as exc:
                error = str(exc.message)
            else:
                logout(request)
                messages.success(request, _("Your account and personal data have been deleted."))
                return redirect("pages:home")
    return render(request, "privacy/delete.html", {"error": error})
