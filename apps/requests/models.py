from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from apps.listings.models import unit_label


class FoodRequest(models.Model):
    """A recipient (or approved NGO) asking for all or part of a listing. Its quantity is held from the start."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACCEPTED = "accepted", _("Accepted")
        DECLINED = "declined", _("Declined")
        CANCELLED = "cancelled", _("Cancelled")
        COLLECTED = "collected", _("Collected")
        COMPLETED = "completed", _("Completed")
        NO_SHOW = "no_show", _("No-show")
        EXPIRED = "expired", _("Expired")

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("recipient"), on_delete=models.CASCADE, related_name="food_requests"
    )
    listing = models.ForeignKey(
        "listings.Listing", verbose_name=_("food listing"), on_delete=models.CASCADE, related_name="requests"
    )
    quantity = models.DecimalField(_("quantity"), max_digits=10, decimal_places=2)
    message = models.TextField(_("message"), blank=True, max_length=500)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING)
    decline_reason = models.TextField(_("reason"), blank=True, max_length=500)
    responded_at = models.DateTimeField(_("answered"), null=True, blank=True)
    collected_at = models.DateTimeField(_("collected"), null=True, blank=True)
    completed_at = models.DateTimeField(_("completed"), null=True, blank=True)
    # Reminders are sent once each (scheduled jobs check these).
    answer_reminded_at = models.DateTimeField(null=True, blank=True)
    pickup_reminded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(_("requested"), auto_now_add=True)
    updated_at = models.DateTimeField(_("last changed"), auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = _("food request")
        verbose_name_plural = _("food requests")
        indexes = [models.Index(fields=["listing", "status"])]
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="request_quantity_positive"),
            # One open request per person per listing, also under a race.
            models.UniqueConstraint(
                fields=["listing", "recipient"],
                condition=Q(status__in=["pending", "accepted"]),
                name="one_open_request_per_listing",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.recipient} → {self.listing}"

    @property
    def unit_label(self) -> str:
        return unit_label(self.listing.unit, self.quantity)
