"""Sri Lanka PDPA: consents people give and withdraw, and their data exports."""

import secrets

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

CONSENT_VERSION = "2026-11"


class Consent(models.Model):
    """One row per choice, never edited: the latest row for a purpose is the person's current answer, and the
    history shows when they agreed or withdrew and to which version of the privacy notice."""

    class Purpose(models.TextChoices):
        EMAIL_ALERTS = "email_alerts", _("Email alerts about new food")
        PUSH = "push", _("Browser notifications")
        LOCATION = "location", _("Using my location to sort food")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="consents")
    purpose = models.CharField(_("purpose"), max_length=20, choices=Purpose.choices)
    granted = models.BooleanField(_("agreed"))
    version = models.CharField(_("notice version"), max_length=20, default=CONSENT_VERSION)
    created_at = models.DateTimeField(_("when"), auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = _("consent")
        verbose_name_plural = _("consents")
        indexes = [models.Index(fields=["user", "purpose", "-created_at"])]

    def __str__(self) -> str:
        return f"{self.user} {self.purpose}={self.granted}"


def _token() -> str:
    return secrets.token_urlsafe(24)


class DataExport(models.Model):
    """A "download my data" file. Built in the background, kept outside the public media folder, served only to
    its owner, and deleted after 48 hours."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Being prepared")
        READY = "ready", _("Ready")
        FAILED = "failed", _("Failed")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="data_exports")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    token = models.CharField(max_length=40, unique=True, default=_token)
    path = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    ready_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("data export")
        verbose_name_plural = _("data exports")

    def __str__(self) -> str:
        return f"{self.user} {self.status}"
