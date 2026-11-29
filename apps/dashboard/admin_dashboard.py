"""Numbers and charts on the admin panel's home page (Unfold DASHBOARD_CALLBACK)."""

import json
from datetime import timedelta

from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.accounts.models import User
from apps.feedback.models import Feedback
from apps.listings.models import Listing
from apps.listings.selectors import available
from apps.organisations.models import NgoProfile
from apps.reports.models import Report
from apps.requests.models import FoodRequest

DAYS = 14


def _per_day(qs, field: str) -> dict:
    rows = qs.annotate(day=TruncDate(field)).values("day").annotate(n=Count("pk"))
    return {row["day"]: row["n"] for row in rows}


def callback(request, context: dict) -> dict:
    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(DAYS - 1, -1, -1)]
    since = timezone.now() - timedelta(days=DAYS)
    posted = _per_day(Listing.objects.filter(created_at__gte=since), "created_at")
    handed = _per_day(
        FoodRequest.objects.filter(status=FoodRequest.Status.COMPLETED, completed_at__gte=since), "completed_at"
    )
    context.update(
        {
            "kpis": [
                {
                    "title": "Food on offer now",
                    "value": available().count(),
                    "link": "admin:listings_listing_changelist",
                },
                {
                    "title": "Requests open",
                    "value": FoodRequest.objects.filter(status__in=["pending", "accepted", "collected"]).count(),
                    "link": "admin:requests_foodrequest_changelist",
                },
                {
                    "title": "Members",
                    "value": User.objects.exclude(role=User.Role.ADMIN).count(),
                    "link": "admin:accounts_user_changelist",
                },
                {
                    "title": "Approved NGOs",
                    "value": NgoProfile.objects.filter(status="approved").count(),
                    "link": "admin:organisations_ngoprofile_changelist",
                },
            ],
            "todo": [
                {
                    "title": "NGOs waiting for approval",
                    "value": NgoProfile.objects.filter(status="pending").count(),
                    "link": "admin:organisations_ngoprofile_changelist",
                    "query": "status__exact=pending",
                },
                {
                    "title": "Open reports",
                    "value": Report.objects.filter(status=Report.Status.OPEN).count(),
                    "link": "admin:reports_report_changelist",
                    "query": "status__exact=open",
                },
                {
                    "title": "Feedback to answer",
                    "value": Feedback.objects.filter(status=Feedback.Status.OPEN).count(),
                    "link": "admin:feedback_feedback_changelist",
                    "query": "status__exact=open",
                },
            ],
            "chart": json.dumps(
                {
                    "labels": [d.strftime("%d %b") for d in days],
                    "datasets": [
                        {
                            "label": "Listings posted",
                            "data": [posted.get(d, 0) for d in days],
                            "backgroundColor": "#157A55",
                        },
                        {
                            "label": "Handovers completed",
                            "data": [handed.get(d, 0) for d in days],
                            "backgroundColor": "#F2A21B",
                        },
                    ],
                }
            ),
        }
    )
    return context
