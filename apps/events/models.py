from datetime import datetime, timedelta

from django.conf import settings
from django.contrib.gis.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

MAX_EVENT_IMAGES = 3
# An event without an end time counts as running for this long after it starts ("Happening now").
DEFAULT_LENGTH = timedelta(hours=3)


class CommunityEvent(models.Model):
    """A community programme run by an approved NGO: a food drive, volunteering day, distribution and so on."""

    class Type(models.TextChoices):
        FOOD_DRIVE = "food_drive", _("Food drive")
        VOLUNTEERING = "volunteering", _("Volunteering")
        DISTRIBUTION = "distribution", _("Food distribution")
        AWARENESS = "awareness", _("Awareness")
        WORKSHOP = "workshop", _("Workshop")
        OTHER = "other", _("Other")

    class Status(models.TextChoices):
        PUBLISHED = "published", _("Published")
        CANCELLED = "cancelled", _("Cancelled")

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("organiser"), on_delete=models.CASCADE, related_name="events"
    )
    title = models.CharField(_("title"), max_length=160)
    description = models.TextField(_("description"), blank=True, max_length=4000)
    type = models.CharField(_("type"), max_length=20, choices=Type.choices)
    district = models.ForeignKey(
        "geo.District", verbose_name=_("district"), on_delete=models.PROTECT, related_name="events"
    )
    location = models.CharField(_("place"), max_length=200)
    point = models.PointField(srid=4326, null=True, blank=True)
    starts_at = models.DateTimeField(_("starts"))
    ends_at = models.DateTimeField(_("ends"), null=True, blank=True)
    capacity = models.PositiveIntegerField(_("places"), null=True, blank=True)
    contact_phone = models.CharField(_("contact phone"), max_length=20, blank=True)
    contact_email = models.EmailField(_("contact email"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PUBLISHED)
    created_at = models.DateTimeField(_("created"), auto_now_add=True)
    updated_at = models.DateTimeField(_("last changed"), auto_now=True)

    class Meta:
        ordering = ["starts_at"]
        verbose_name = _("event")
        verbose_name_plural = _("events")
        indexes = [models.Index(fields=["status", "starts_at"])]
        constraints = [
            models.CheckConstraint(
                condition=Q(ends_at__isnull=True) | Q(ends_at__gt=models.F("starts_at")), name="event_ends_after_start"
            ),
            models.CheckConstraint(
                condition=Q(capacity__isnull=True) | Q(capacity__gte=1), name="event_capacity_min_1"
            ),
        ]

    def __str__(self) -> str:
        return self.title

    def has_ended(self, now: datetime | None = None) -> bool:
        return (self.ends_at or self.starts_at) < (now or timezone.now())

    def is_over(self) -> bool:
        """Like has_ended, but an event without an end time is still running for a while after it starts."""
        return (self.ends_at or self.starts_at + DEFAULT_LENGTH) < timezone.now()


class EventImage(models.Model):
    event = models.ForeignKey(CommunityEvent, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(_("photo"), upload_to="events/%Y/%m/")
    position = models.PositiveSmallIntegerField(_("order"), default=1)

    class Meta:
        ordering = ["position"]
        verbose_name = _("event photo")
        verbose_name_plural = _("event photos")

    def __str__(self) -> str:
        return f"{self.event} #{self.position}"


class EventSignup(models.Model):
    event = models.ForeignKey(CommunityEvent, on_delete=models.CASCADE, related_name="signups")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="event_signups", verbose_name=_("person")
    )
    created_at = models.DateTimeField(_("signed up"), auto_now_add=True)
    reminded_hour_at = models.DateTimeField(null=True, blank=True)
    reminded_start_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("event sign-up")
        verbose_name_plural = _("event sign-ups")
        constraints = [models.UniqueConstraint(fields=["event", "user"], name="one_signup_per_person")]

    def __str__(self) -> str:
        return f"{self.user} @ {self.event}"


class EventSubscriber(models.Model):
    """Anyone, signed in or not, can get an email when an NGO publishes a new event."""

    email = models.EmailField(_("email address"), unique=True)
    created_at = models.DateTimeField(_("created"), auto_now_add=True)
    requested_at = models.DateTimeField(_("confirmation sent"), null=True, blank=True, editable=False)
    # Empty until the person at this address presses Confirm; no event email goes there before that.
    confirmed_at = models.DateTimeField(_("confirmed"), null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("event email subscriber")
        verbose_name_plural = _("event email subscribers")

    def __str__(self) -> str:
        return self.email
