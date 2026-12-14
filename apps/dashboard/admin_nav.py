"""The admin panel's side menu, theme and stylesheet (Unfold settings that depend on the request)."""

from typing import Any

from django.apps import apps
from django.http import HttpRequest
from django.templatetags.static import static
from django.urls import reverse
from django.utils.text import capfirst
from django.utils.translation import gettext as _

from apps.core.views import THEME_COOKIE
from apps.feedback.models import Feedback
from apps.organisations.models import NgoProfile
from apps.pages.models import ContactMessage
from apps.reports.models import Report


def theme(request: HttpRequest) -> str | None:
    """The panel follows the same light or dark choice as the site. None lets the device decide."""
    value = request.COOKIES.get(THEME_COOKIE)
    return value if value in {"light", "dark"} else None


def stylesheet(request: HttpRequest) -> str:
    return static("adm/admin.css")


def script(request: HttpRequest) -> str:
    return static("adm/keep.js")


def favicon(request: HttpRequest) -> str:
    return static("img/favicon-se.ico")


def home_url(request: HttpRequest) -> str:
    return reverse("pages:home")


def waiting() -> dict[str, int]:
    """Things only the admin can move forward. Shown as badges in the menu and as tiles on the home page."""
    return {
        "organisations.NgoProfile": NgoProfile.objects.filter(status=NgoProfile.Status.PENDING).count(),
        "reports.Report": Report.objects.filter(status=Report.Status.OPEN).count(),
        "feedback.Feedback": Feedback.objects.filter(status=Feedback.Status.OPEN).count(),
        "pages.ContactMessage": ContactMessage.objects.filter(handled=False).count(),
    }


def _item(title: str, icon: str, link: str, badge: int = 0) -> dict:
    item: dict = {"title": title, "icon": icon, "icon_template": "admin_se/icon.html", "link": link}
    if badge:
        item["badge"] = badge
    return item


def _model(label: str, icon: str, counts: dict[str, int]) -> dict:
    meta = apps.get_model(label)._meta
    link = reverse(f"admin:{meta.app_label}_{meta.model_name}_changelist")
    # The menu uses the same words as the page heading it leads to.
    return _item(str(capfirst(meta.verbose_name_plural)), icon, link, counts.get(label, 0))


def navigation(request: HttpRequest) -> list[dict]:
    counts = waiting()
    groups = [
        (
            _("People"),
            [("accounts.User", "users"), ("organisations.NgoProfile", "hand-heart"), ("account.EmailAddress", "mail")],
        ),
        (
            _("Sharing"),
            [
                ("listings.Listing", "package"),
                ("requests.FoodRequest", "inbox"),
                ("events.CommunityEvent", "calendar-heart"),
                ("events.EventSubscriber", "megaphone"),
                ("ratings.Rating", "star"),
            ],
        ),
        (
            _("Reports and messages"),
            [("reports.Report", "flag"), ("feedback.Feedback", "message-circle"), ("pages.ContactMessage", "mail")],
        ),
        (
            _("System"),
            [
                ("core.AuditLog", "eye"),
                ("notifications.Notification", "bell"),
                ("geo.District", "map-pin"),
                ("sites.Site", "earth"),
            ],
        ),
    ]
    menu: list[dict[str, Any]] = [{"items": [_item(_("Home"), "house", reverse("admin:index"))]}]
    menu += [{"title": title, "items": [_model(label, icon, counts) for label, icon in rows]} for title, rows in groups]
    return menu
