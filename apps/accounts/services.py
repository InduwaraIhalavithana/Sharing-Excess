from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.core.errors import DomainError, NotAllowed, NotFound
from apps.core.images import to_webp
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
    """Suspend or restore an account. A suspended person cannot sign in or act; the admin account is protected.
    The admin panel calls `moderation.suspend`, which also takes the person's food and events off the site."""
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


@transaction.atomic
def update_profile(
    user: User, *, name: str, phone: str, district: District, language: str, avatar=None, remove_avatar: bool = False
) -> User:
    name = name.strip()
    if not name:
        raise DomainError(_("Tell us your name."))
    user.name = name
    user.phone = phone.strip()
    user.district = district
    user.language = language if language in {"en", "si", "ta"} else "en"
    if remove_avatar and user.avatar:
        user.avatar.delete(save=False)
        user.avatar = ""  # type: ignore[assignment]
    if avatar:
        if user.avatar:
            user.avatar.delete(save=False)
        user.avatar = to_webp(avatar, 320)  # type: ignore[assignment]
    user.save()
    return user


@transaction.atomic
def update_alerts(user: User, *, districts, categories: list[str], radius_km: int | None, email: bool) -> User:
    user.alert_categories = list(categories)
    user.alert_radius_km = radius_km
    user.alert_email = email
    user.save(update_fields=["alert_categories", "alert_radius_km", "alert_email"])
    user.alert_districts.set(districts)
    return user
