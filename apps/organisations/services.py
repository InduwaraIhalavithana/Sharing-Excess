from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.core.errors import DomainError, NotAllowed, NotFound
from apps.core.events import emit
from apps.core.services import audit
from apps.organisations.models import NgoProfile


def _decide(admin: User, profile_id: int, status: str, reason: str = "") -> NgoProfile:
    if not admin.is_admin:
        raise NotAllowed(_("Only the admin can do this."))
    profile = NgoProfile.objects.select_for_update().select_related("user").filter(pk=profile_id).first()
    if profile is None:
        raise NotFound(_("Organisation not found."))
    profile.status = status
    profile.reject_reason = reason
    profile.reviewed_at = timezone.now()
    profile.save()
    audit(admin, f"ngo.{status}", profile, reason=reason)
    emit(f"ngo_{status}", profile_id=profile.pk)
    return profile


@transaction.atomic
def approve_ngo(admin: User, profile_id: int) -> NgoProfile:
    return _decide(admin, profile_id, NgoProfile.Status.APPROVED)


@transaction.atomic
def reject_ngo(admin: User, profile_id: int, reason: str) -> NgoProfile:
    reason = reason.strip()
    if not reason:
        raise DomainError(_("Give a reason so the organisation knows what to fix."))
    return _decide(admin, profile_id, NgoProfile.Status.REJECTED, reason)
