from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.core.errors import NotAllowed, NotFound
from apps.core.services import audit
from apps.geo.models import District
from apps.organisations.models import NgoProfile


@transaction.atomic
def complete_signup(user: User, *, name: str, role: str, district: District, org_name: str, language: str) -> User:
    """Fill in the profile chosen at sign-up. The admin role can never be chosen here."""
    if role not in {User.Role.DONOR, User.Role.RECIPIENT, User.Role.NGO}:
        raise ValueError("invalid role")
    user.name = name.strip()
    user.role = role
    user.district = district
    user.language = language if language in {"en", "si", "ta"} else "en"
    user.save()
    if role == User.Role.NGO:
        NgoProfile.objects.update_or_create(user=user, defaults={"org_name": org_name.strip()})
    return user


@transaction.atomic
def ensure_admin(email: str, password: str) -> tuple[User, bool]:
    """Create the single admin account, or update its password. Returns (user, created)."""
    email = email.strip().lower()
    user = User.objects.filter(email=email).first()
    created = user is None
    if user is None:
        user = User(email=email, name="Admin")
    user.role = User.Role.ADMIN
    user.is_staff = True
    user.is_superuser = True
    user.is_active = True
    user.password = make_password(password)
    user.save()
    from allauth.account.models import EmailAddress  # allauth's own table; a verified primary address

    EmailAddress.objects.update_or_create(user=user, email=email, defaults={"verified": True, "primary": True})
    return user, created


@transaction.atomic
def set_suspended(admin: User, user_id: int, suspended: bool) -> User:
    """Suspend or restore an account. A suspended person cannot sign in or act; the admin account is protected."""
    if not admin.is_admin:
        raise NotAllowed(_("Only the admin can do this."))
    user = User.objects.select_for_update().filter(pk=user_id).first()
    if user is None:
        raise NotFound(_("Account not found."))
    if user.is_admin:
        raise NotAllowed(_("The admin account cannot be changed here."))
    user.is_suspended = suspended
    user.is_active = not suspended
    user.save(update_fields=["is_suspended", "is_active"])
    audit(admin, "user.suspend" if suspended else "user.restore", user)
    return user
