"""Readable, translated names for the codes the audit log stores."""

from django.apps import apps
from django.utils.text import capfirst
from django.utils.translation import gettext_lazy as _

# code: (label, lucide icon, colour)
ACTIONS = {
    "ngo.approved": (_("Organisation approved"), "circle-check", "leaf"),
    "ngo.rejected": (_("Organisation rejected"), "x", "red"),
    "user.suspend": (_("Account suspended"), "x", "red"),
    "user.restore": (_("Account restored"), "circle-check", "leaf"),
    "user.erase": (_("Account erased"), "x", "red"),
    "listing.close": (_("Listing closed"), "x", "mango"),
    "listing.delete": (_("Listing deleted"), "x", "red"),
    "event.cancel": (_("Event cancelled"), "calendar-heart", "mango"),
    "event.delete": (_("Event deleted"), "x", "red"),
    "feedback.reply": (_("Feedback answered"), "message-circle", "bark"),
    "feedback.reopen": (_("Feedback reopened"), "message-circle", "mango"),
    "report.actioned": (_("Report: action taken"), "flag", "leaf"),
    "report.dismissed": (_("Report dismissed"), "flag", "bark"),
}


def action_label(code: str) -> str:
    return str(ACTIONS[code][0]) if code in ACTIONS else code


def action_style(code: str) -> tuple[str, str]:
    return ACTIONS[code][1:] if code in ACTIONS else ("eye", "bark")


def type_label(label: str) -> str:
    """`audit()` stores the record's model as "app.model"."""
    try:
        return str(capfirst(apps.get_model(label)._meta.verbose_name))
    except (LookupError, ValueError):
        return label
