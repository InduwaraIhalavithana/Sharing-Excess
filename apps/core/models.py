from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.labels import action_label


class IdempotencyKey(models.Model):
    """One row per (person, key, action): a retried or double-clicked form returns the first result instead of
    creating a second one. Keys are kept for 24 hours (cleaned up by a scheduled job in Phase 5)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    key = models.CharField(max_length=64)
    scope = models.CharField(max_length=60)
    result_id = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "key", "scope"], name="idempotency_once")]
        indexes = [models.Index(fields=["created_at"])]

    def __str__(self) -> str:
        return f"{self.scope}:{self.key}"


class AuditLog(models.Model):
    """Who did what to which record. Every admin action and every moderation decision is written here."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("by"), on_delete=models.SET_NULL, null=True, related_name="+"
    )
    action = models.CharField(_("action"), max_length=60)
    target_type = models.CharField(_("record type"), max_length=60)
    target_id = models.CharField(_("record number"), max_length=40)
    target_repr = models.CharField(_("record"), max_length=200)
    detail = models.JSONField(_("details"), default=dict, blank=True)
    created_at = models.DateTimeField(_("when"), auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("audit log entry")
        verbose_name_plural = _("audit log")

    def __str__(self) -> str:
        return f"{action_label(self.action)} · {self.target_repr}"


class ImportedRecord(models.Model):
    """Which v2 row became which v3 row (`manage.py import_v2`). Lets the import run again without making copies."""

    source = models.CharField(max_length=40)  # the v2 table
    source_id = models.PositiveBigIntegerField()
    target_id = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["source", "source_id"], name="imported_once")]

    def __str__(self) -> str:
        return f"{self.source}#{self.source_id} -> {self.target_id}"
