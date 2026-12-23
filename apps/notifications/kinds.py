"""Every notification kind and its text (Factory method: `render` builds the text for one notification).

Texts are translated when they are read, so a person who switches to Sinhala sees old notifications in Sinhala too.
Parameters hold only names, numbers and codes: food = listing title, qty + unit, who = person or organisation,
reason = what the other person typed, event = event title.
"""

import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

from apps.geo.models import District
from apps.listings.models import Unit, unit_label

log = logging.getLogger("sharing_excess.notifications")


@dataclass(frozen=True)
class Text:
    title: str
    body: str
    fallback: bool = False  # True for the plain line of a row that cannot be built: shown in the inbox, never sent


KINDS: dict[str, tuple[Promise, Promise]] = {
    "request_created": (
        _("%(who)s requested your food"),
        _("%(qty)s %(unit)s of %(food)s. It is held for them until you answer."),
    ),
    "request_accepted": (
        _("Your request was accepted"),
        _("%(qty)s %(unit)s of %(food)s is yours. You can now see the pickup details."),
    ),
    "request_declined": (_("Your request was declined"), _("%(food)s. Reason: %(reason)s")),
    "request_expired": (_("Your request expired"), _("%(food)s expired before the donor answered.")),
    "request_cancelled": (_("%(who)s cancelled the request"), _("%(qty)s %(unit)s of %(food)s is back on offer.")),
    "request_collected": (_("%(who)s marked the food as collected"), _("%(food)s")),
    "request_completed": (_("Handover completed"), _("%(food)s. Please rate how it went.")),
    "request_no_show": (
        _("You were marked as not collecting the food"),
        _("%(food)s. If this is a mistake, contact the donor."),
    ),
    "listing_removed": (_("Your food listing was removed by the admin"), _("%(food)s. Reason: %(reason)s")),
    "ngo_approved": (_("Your organisation is approved"), _("You can now request food and publish events.")),
    "ngo_rejected": (_("Your organisation was not approved"), _("Reason: %(reason)s")),
    "event_cancelled": (_("An event you joined was cancelled"), _("%(event)s")),
    "event_changed": (_("An event you joined has changed"), _("%(event)s. Check the new time and place.")),
    "pickup_changed": (
        _("The pickup details changed"),
        _("%(food)s. Open your request to see the new address and time."),
    ),
    "food_removed": (
        _("Food you asked for was removed"),
        _("The admin removed %(food)s, so your request has ended."),
    ),
    "rating_received": (_("You received a rating"), _("%(stars)s stars for %(food)s.")),
    "feedback_replied": (_("The admin replied to your feedback"), _("Open it to read the reply.")),
    "food_alert": (
        _("New food near you: %(food)s"),
        _("%(qty)s %(unit)s in %(area)s, %(district)s. Request it before it is gone."),
    ),
    "answer_reminder": (
        _("%(who)s is waiting for your answer"),
        _("%(qty)s %(unit)s of %(food)s is held for them until you accept or decline."),
    ),
    "pickup_reminder": (
        _("Collect your food soon"),
        _("%(food)s expires in less than an hour. Arrange the pickup with the donor now."),
    ),
    "event_reminder": (_("Your event starts in an hour"), _("%(event)s at %(place)s.")),
    "event_starting": (_("Your event is starting"), _("%(event)s at %(place)s.")),
    "export_ready": (_("Your data is ready to download"), _("The file is kept for 48 hours.")),
    "signin_blocked": (
        _("Several wrong passwords were entered for your account"),
        _(
            "Sign-in from that device was paused for a few minutes. Your own devices are not affected. "
            "If it was not you, you do not need to do anything; if you are worried, change your password in Settings."
        ),
    ),
}

# Kinds that also go out by email (food alerts only when the person chose email alerts).
EMAIL_KINDS = frozenset(
    {
        "request_created",
        "request_accepted",
        "request_declined",
        "request_cancelled",
        "request_expired",
        "request_no_show",
        "request_completed",
        "listing_removed",
        "ngo_approved",
        "ngo_rejected",
        "event_cancelled",
        "event_changed",
        "pickup_changed",
        "food_removed",
        "feedback_replied",
        "food_alert",
        "answer_reminder",
        "pickup_reminder",
        "event_reminder",
        "event_starting",
        "export_ready",
        "signin_blocked",
    }
)


_warned: set[str] = set()  # kinds already reported in this process, so a bad row warns once, not on every page view


def _fallback(kind: str, problem: str, detail: str = "") -> Text:
    """A plain line for a row that cannot be built. The log holds the kind and the missing name, never the values."""
    if kind not in _warned:
        _warned.add(kind)
        log.warning("notification cannot be shown: %s", problem, extra={"kind": kind[:60], "detail": detail[:60]})
    return Text(str(_("Notification")), str(_("This notification can no longer be shown.")), fallback=True)


def render(kind: str, params: dict[str, Any]) -> Text:
    if kind not in KINDS:
        return _fallback(kind, "unknown kind")
    title, body = KINDS[kind]
    try:
        values = dict(params)
        if "unit" in values and values["unit"] in Unit.values:
            values["unit"] = unit_label(values["unit"], Decimal(values.get("qty") or 0))
        if not values.get("reason"):
            values["reason"] = "-"
        if "district" in values:  # stored as a slug, shown in the reader's language
            district = District.objects.filter(slug=values["district"]).first()
            values["district"] = district.label if district else values["district"]
        return Text(str(title) % values, str(body) % values)
    except KeyError as missing:  # a parameter the text needs was never stored
        return _fallback(kind, "missing parameter", str(missing.args[0]))
    except (TypeError, ValueError, ArithmeticError):  # a stored value the text cannot format
        return _fallback(kind, "bad parameter")
