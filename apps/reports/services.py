from typing import Any

from django.db import models, transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.core.errors import DomainError, NotAllowed, NotFound
from apps.core.events import emit
from apps.core.services import audit
from apps.events.models import CommunityEvent
from apps.listings.models import Listing
from apps.reports.models import Report
from apps.requests.models import FoodRequest

TARGETS: dict[str, type[models.Model]] = {
    Report.Target.LISTING: Listing,
    Report.Target.USER: User,
    Report.Target.EVENT: CommunityEvent,
    Report.Target.REQUEST: FoodRequest,
}


def file_report(reporter: Any, target_type: str, target_id: int, reason: str) -> tuple[Report, bool]:
    """Returns (report, created). Reporting the same thing twice while it is open does not add a second report.
    Rate limits are applied by the view (10 an hour per person or address)."""
    model = TARGETS.get(target_type)
    if model is None:
        raise DomainError(_("Choose what you are reporting."))
    if not model._default_manager.filter(pk=target_id).exists():
        raise NotFound(_("That item no longer exists."))
    reason = reason.strip()
    if len(reason) < 3:
        raise DomainError(_("Tell us what is wrong."))
    me = reporter if getattr(reporter, "is_authenticated", False) else None
    if me and target_type == Report.Target.USER and me.pk == target_id:
        raise DomainError(_("You cannot report yourself."))
    if me:
        existing = Report.objects.filter(
            reporter=me, target_type=target_type, target_id=target_id, status=Report.Status.OPEN
        ).first()
        if existing:
            return existing, False
    report = Report.objects.create(reporter=me, target_type=target_type, target_id=target_id, reason=reason[:1000])
    emit("report_filed", report_id=report.pk)
    return report, True


@transaction.atomic
def resolve_report(admin: User, report_id: int, status: str, note: str = "") -> Report:
    if not admin.is_admin:
        raise NotAllowed(_("Only the admin can do this."))
    if status not in Report.Status.values:
        raise DomainError(_("That is not a valid status."))
    report = Report.objects.select_for_update().filter(pk=report_id).first()
    if report is None:
        raise NotFound(_("Report not found."))
    report.status = status
    report.admin_note = note.strip()
    report.resolved_at = None if status == Report.Status.OPEN else timezone.now()
    report.save()
    audit(admin, f"report.{status}", report, note=report.admin_note)
    return report
