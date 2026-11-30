from typing import ClassVar

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager["User"]):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("An email address is required")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.update(is_staff=True, is_superuser=True, role=User.Role.ADMIN)
        return self.create_user(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        DONOR = "donor", _("Donor")
        RECIPIENT = "recipient", _("Recipient")
        NGO = "ngo", _("NGO")
        ADMIN = "admin", _("Admin")

    username = None  # type: ignore[assignment]  # sign-in is by email
    first_name = None  # type: ignore[assignment]
    last_name = None  # type: ignore[assignment]
    email = models.EmailField(_("email address"), unique=True)
    name = models.CharField(_("name"), max_length=120)
    role = models.CharField(_("role"), max_length=12, choices=Role.choices, default=Role.RECIPIENT)
    district = models.ForeignKey(
        "geo.District", verbose_name=_("district"), on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    phone = models.CharField(_("phone"), max_length=20, blank=True)
    language = models.CharField(_("language"), max_length=5, default="en")
    is_suspended = models.BooleanField(_("suspended"), default=False)
    avatar = models.ImageField(_("photo"), upload_to="avatars/%Y/", blank=True)
    # Food alerts (sent from Phase 5): which districts or how far, which kinds of food, and how.
    alert_districts = models.ManyToManyField(
        "geo.District", verbose_name=_("alert districts"), blank=True, related_name="+"
    )
    alert_categories = ArrayField(
        models.CharField(max_length=20), verbose_name=_("alert food types"), default=list, blank=True
    )
    alert_radius_km = models.PositiveSmallIntegerField(_("alert distance (km)"), null=True, blank=True)
    alert_email = models.BooleanField(_("email alerts"), default=True)
    alert_push = models.BooleanField(_("browser alerts"), default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    objects: ClassVar[UserManager] = UserManager()  # type: ignore[assignment]

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")

    def __str__(self) -> str:
        return self.name or self.email

    # There are no first and last names (AbstractUser's versions would print "None None" in the admin panel).
    def get_full_name(self) -> str:
        return self.name

    def get_short_name(self) -> str:
        return self.name.split(" ")[0] if self.name else ""

    @property
    def is_admin(self) -> bool:
        return self.role == self.Role.ADMIN
