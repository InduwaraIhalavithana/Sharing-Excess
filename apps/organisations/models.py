from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class NgoProfile(models.Model):
    """Organisation details of an NGO account. NGOs can request food and post events only once approved (Phase 2)."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Waiting for approval")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ngo_profile", verbose_name=_("account")
    )
    org_name = models.CharField(_("organisation name"), max_length=200)
    description = models.TextField(_("about the organisation"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.PENDING)
    reject_reason = models.TextField(_("reason for rejecting"), blank=True)
    reviewed_at = models.DateTimeField(_("reviewed"), null=True, blank=True)
    created_at = models.DateTimeField(_("created"), auto_now_add=True)

    class Meta:
        verbose_name = _("NGO profile")
        verbose_name_plural = _("NGO profiles")

    def __str__(self) -> str:
        return self.org_name
