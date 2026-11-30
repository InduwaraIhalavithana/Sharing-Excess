"""What the Help page says. Answers follow docs/rules.md."""

from typing import Any

from django.urls import reverse
from django.utils.translation import gettext as _


def groups() -> list[dict[str, Any]]:
    asking = [
        (
            _("How do I ask for something?"),
            _("Open it, choose how much you need and send the request. It is held for you until the donor answers."),
        ),
        (
            _("When do I see the address?"),
            _("After the donor accepts. Until then you see only the town and district."),
        ),
        (_("What if I can no longer come?"), _("Open the request and cancel it, so someone else can have it.")),
    ]
    giving = [
        (
            _("What can I give?"),
            _("Food that is safe to eat, and clothes, school, household and baby items in good condition."),
        ),
        (
            _("How do I answer a request?"),
            _("On your dashboard, accept it or decline it with a reason. Accepting shares your contact details."),
        ),
        (
            _("What if nobody comes to collect?"),
            _("Open the request and mark that they did not come. The amount goes back on offer."),
        ),
    ]
    ngos = [
        (
            _("How does an NGO join?"),
            _("Sign up as an NGO. After the admin approves it, you can ask for things and publish events."),
        ),
    ]
    account = [
        (
            _("I forgot my password. What now?"),
            _("Sign in with a code sent to your email, or reset your password on the sign-in page."),
        ),
        (
            _("How do I change the language or theme?"),
            _("Use the switches at the top of the page. On a phone they are inside the menu."),
        ),
        (
            _("How do I report something?"),
            _("Use “Report a problem” on the listing, person or event. The admin looks into it."),
        ),
        (
            _("How do I get or delete my data?"),
            _("Open Settings, then “Privacy and your data”. You can download everything or delete your account."),
        ),
    ]
    return [
        {"title": _("Asking for things"), "questions": asking},
        {"title": _("Giving things"), "questions": giving},
        {"title": _("Organisations"), "questions": ngos},
        {"title": _("Account and safety"), "questions": account},
    ]


def tour_links(user: Any) -> list[tuple[str, str, str]]:
    links = [
        ("house", _("Home"), reverse("pages:home")),
        ("search", _("Find"), reverse("listings:find")),
        ("calendar-heart", _("Events"), reverse("events:list")),
        ("users", _("NGOs"), reverse("organisations:list")),
        ("info", _("About"), reverse("pages:about")),
    ]
    if user.is_authenticated and not user.is_admin:
        links.append(("layout-dashboard", _("Dashboard"), reverse("dashboard:home")))
        if user.role == "donor":
            links.append(("plus", _("Share something"), reverse("listings:post")))
        links += [
            ("inbox", _("Requests"), reverse("requests:list")),
            ("bell", _("Notifications"), reverse("notifications:list")),
            ("sliders-horizontal", _("Settings"), reverse("settings")),
            ("shield-check", _("Privacy and your data"), reverse("privacy:home")),
        ]
    return links
