"""Numbers, charts and queues on the admin panel's home page (Unfold DASHBOARD_CALLBACK)."""

from datetime import date, timedelta

from django.db.models import Count, QuerySet
from django.db.models.functions import TruncDate
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.accounts.models import User
from apps.core.labels import action_label, action_style
from apps.core.models import AuditLog
from apps.dashboard.admin_nav import waiting
from apps.listings.models import CATEGORY_EMOJI, Category, Listing
from apps.listings.selectors import available
from apps.organisations.models import NgoProfile
from apps.requests.models import FoodRequest

DAYS = 14
OPEN_REQUESTS = ["pending", "accepted", "collected"]
BAR_MAX = 100  # the chart's SVG height


def _per_day(qs: QuerySet, field: str) -> dict[date, int]:
    rows = qs.annotate(day=TruncDate(field)).values("day").annotate(n=Count("pk"))
    return {row["day"]: row["n"] for row in rows}


def _chart(today: date) -> list[dict]:
    days = [today - timedelta(days=i) for i in range(DAYS - 1, -1, -1)]
    since = timezone.now() - timedelta(days=DAYS)
    posted = _per_day(Listing.objects.filter(created_at__gte=since), "created_at")
    handed = _per_day(
        FoodRequest.objects.filter(status=FoodRequest.Status.COMPLETED, completed_at__gte=since), "completed_at"
    )
    top = max([*posted.values(), *handed.values(), 1])
    bars = []
    for day in days:
        a, b = posted.get(day, 0), handed.get(day, 0)
        ha, hb = round(a * BAR_MAX / top), round(b * BAR_MAX / top)
        bars.append({"day": day, "posted": a, "handed": b, "ha": ha, "ya": BAR_MAX - ha, "hb": hb, "yb": BAR_MAX - hb})
    return bars


def _todo(counts: dict[str, int]) -> list[dict]:
    rows = [
        (
            "organisations.NgoProfile",
            _("Organisations waiting for approval"),
            "hand-heart",
            "gold",
            reverse("admin:organisations_ngoprofile_changelist") + "?status__exact=pending",
        ),
        (
            "reports.Report",
            _("Open reports"),
            "flag",
            "red",
            reverse("admin:reports_report_changelist") + "?status__exact=open",
        ),
        (
            "feedback.Feedback",
            _("Feedback to answer"),
            "message-circle",
            "blue",
            reverse("admin:feedback_feedback_changelist") + "?status__exact=open",
        ),
        (
            "pages.ContactMessage",
            _("Messages to handle"),
            "mail",
            "mango",
            reverse("admin:pages_contactmessage_changelist") + "?handled__exact=0",
        ),
    ]
    return [
        {"label": label, "icon": icon, "tone": tone, "link": link, "value": counts[key]}
        for key, label, icon, tone, link in rows
    ]


def _kpis() -> list[dict]:
    week = timezone.now() - timedelta(days=7)
    members = User.objects.exclude(role=User.Role.ADMIN)
    open_requests = FoodRequest.objects.filter(status__in=OPEN_REQUESTS)
    approved = NgoProfile.objects.filter(status=NgoProfile.Status.APPROVED)
    rows = [
        (
            _("Food on offer now"),
            "package",
            "leaf",
            available().count(),
            available().filter(created_at__gte=week).count(),
            "listings_listing",
        ),
        (
            _("Requests open"),
            "inbox",
            "mango",
            open_requests.count(),
            open_requests.filter(created_at__gte=week).count(),
            "requests_foodrequest",
        ),
        (
            _("Members"),
            "users",
            "blue",
            members.count(),
            members.filter(date_joined__gte=week).count(),
            "accounts_user",
        ),
        (
            _("Approved organisations"),
            "hand-heart",
            "gold",
            approved.count(),
            approved.filter(reviewed_at__gte=week).count(),
            "organisations_ngoprofile",
        ),
    ]
    return [
        {
            "label": label,
            "icon": icon,
            "tone": tone,
            "value": value,
            "new": new,
            "link": reverse(f"admin:{name}_changelist"),
        }
        for label, icon, tone, value, new, name in rows
    ]


def _shares() -> list[dict]:
    """The kinds of thing on offer right now, as a share of everything on offer."""
    rows = available().values("category").annotate(n=Count("pk")).order_by("-n", "category")
    total = sum(row["n"] for row in rows)
    return [
        {
            "emoji": CATEGORY_EMOJI.get(row["category"], "🎁"),
            "label": Category(row["category"]).label,
            "percent": round(row["n"] * 100 / total),
        }
        for row in rows[:4]
    ]


def _activity() -> list[dict]:
    rows = []
    for entry in AuditLog.objects.all()[:4]:
        icon, tone = action_style(entry.action)
        rows.append(
            {
                "label": action_label(entry.action),
                "icon": icon,
                "tone": tone,
                "who": entry.target_repr,
                "when": entry.created_at,
            }
        )
    return rows


def callback(request, context: dict) -> dict:
    today = timezone.localdate()
    todo = _todo(waiting())
    context.update(
        {
            "today": today,
            "todo": todo,
            "todo_total": sum(t["value"] for t in todo),
            "kpis": _kpis(),
            "chart": _chart(today),
            "pending_ngo": NgoProfile.objects.filter(status=NgoProfile.Status.PENDING)
            .select_related("user__district")
            .order_by("created_at")
            .first(),
            "activity": _activity(),
            "shares": _shares(),
        }
    )
    return context
