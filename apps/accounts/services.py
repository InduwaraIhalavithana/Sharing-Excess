from django.contrib.auth.hashers import make_password
from django.db import transaction

from apps.accounts.models import User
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
