"""First-run tips per role. Each step points at an element with data-tour-target="..." on the dashboard;
a test checks that every target exists on the page, so the tour always matches the screen."""

from django.utils.translation import gettext as _

from apps.accounts.models import User


def steps_for(role: str, ngo_approved: bool = False) -> list[dict[str, str]]:
    if role == User.Role.DONOR:
        return [
            {
                "target": "post-button",
                "title": _("Share food"),
                "body": _(
                    "Share food or essentials with a photo, how much there is and until when. It goes live at once."
                ),
            },
            {
                "target": "incoming",
                "title": _("Answer requests"),
                "body": _(
                    "Requests arrive here by themselves. Accept to share contact details, or decline with a reason."
                ),
            },
            {
                "target": "my-listings",
                "title": _("Your listings"),
                "body": _("Edit or close your food here. It leaves the site by itself when it expires."),
            },
            {
                "target": "stats",
                "title": _("Your impact"),
                "body": _("Meals and kilograms you have shared, and how people rate you."),
            },
        ]
    steps = [
        {
            "target": "find-button",
            "title": _("Find food"),
            "body": _("Food nearest to you comes first. Ask for what you need: it is held for you at once."),
        },
        {
            "target": "stats",
            "title": _("Your requests"),
            "body": _("Follow each request here. The pickup address and phone appear once the donor accepts."),
        },
    ]
    if role == User.Role.NGO and ngo_approved:
        # The events come first on an NGO's page, so they come first in the tour.
        steps.insert(
            0,
            {
                "target": "my-events",
                "title": _("Your events"),
                "body": _("Publish food drives and volunteer days here. People can join, and you see who is coming."),
            },
        )
    if role == User.Role.NGO and not ngo_approved:
        steps.insert(
            0,
            {
                "target": "ngo-status",
                "title": _("Waiting for approval"),
                "body": _("The admin checks each organisation. You will get a notification when it is done."),
            },
        )
    return steps
