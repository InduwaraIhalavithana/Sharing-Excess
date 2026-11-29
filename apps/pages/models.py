from django.db import models
from django.utils.translation import gettext_lazy as _


class ContactMessage(models.Model):
    """A message from the contact page. The admin reads them in the panel; nothing is emailed from the request."""

    name = models.CharField(_("name"), max_length=120)
    email = models.EmailField(_("email address"))
    message = models.TextField(_("message"), max_length=3000)
    handled = models.BooleanField(_("handled"), default=False)
    created_at = models.DateTimeField(_("sent"), auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("contact message")
        verbose_name_plural = _("contact messages")

    def __str__(self) -> str:
        return f"{self.name}: {self.message[:50]}"
