from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _


class Feedback(models.Model):
    """Private feedback from a member to the admin, optionally about one completed handover."""

    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        RESOLVED = "resolved", _("Answered")

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("from"), on_delete=models.CASCADE, related_name="feedback"
    )
    request = models.ForeignKey(
        "requests.FoodRequest",
        verbose_name=_("food request"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="feedback",
    )
    rating = models.PositiveSmallIntegerField(_("stars"), null=True, blank=True)
    comment = models.TextField(_("comment"), max_length=3000)
    image = models.ImageField(_("photo"), upload_to="feedback/%Y/%m/", blank=True)
    admin_reply = models.TextField(_("reply"), blank=True)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(_("sent"), auto_now_add=True)
    replied_at = models.DateTimeField(_("replied"), null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("feedback")
        verbose_name_plural = _("feedback")
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__isnull=True) | (Q(rating__gte=1) & Q(rating__lte=5)), name="feedback_rating_1_to_5"
            ),
            models.UniqueConstraint(
                fields=["author", "request"], condition=Q(request__isnull=False), name="one_feedback_per_handover"
            ),
        ]

    def __str__(self) -> str:
        return self.comment[:60]
