from typing import Any

from django.db.models import QuerySet

from apps.accounts.models import User
from apps.accounts.selectors import is_active_member
from apps.organisations.models import NgoProfile


def is_approved_ngo(user: Any) -> bool:
    if getattr(user, "role", None) != User.Role.NGO:
        return False
    return NgoProfile.objects.filter(user_id=user.pk, status=NgoProfile.Status.APPROVED).exists()


def can_request_food(user: Any) -> bool:
    """Recipients, and NGOs once the admin has approved them."""
    if not is_active_member(user):
        return False
    return user.role == User.Role.RECIPIENT or is_approved_ngo(user)


def ngo_directory(district_id: int | None = None) -> QuerySet[NgoProfile]:
    """Approved organisations whose accounts are active. The directory never shows an email or phone number."""
    qs = NgoProfile.objects.filter(
        status=NgoProfile.Status.APPROVED, user__is_active=True, user__is_suspended=False
    ).select_related("user__district")
    if district_id:
        qs = qs.filter(user__district_id=district_id)
    return qs.order_by("org_name")
