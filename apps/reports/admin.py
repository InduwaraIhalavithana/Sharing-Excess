from typing import Any

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.core.admin import run_for_each
from apps.reports.models import Report
from apps.reports.services import resolve_report


@admin.register(Report)
class ReportAdmin(ModelAdmin):
    list_display = ["__str__", "reason", "reporter", "status_label", "created_at"]

    @display(
        description=_("status"),
        ordering="status",
        label={"open": "warning", "actioned": "success", "dismissed": "info"},
    )
    def status_label(self, obj: Any) -> tuple[str, str]:
        return obj.status, obj.get_status_display()

    list_filter = ["status", "target_type"]
    search_fields = ["reason", "reporter__email"]
    readonly_fields = ["reporter", "target_type", "target_id", "reason", "status", "created_at", "resolved_at"]
    fields = ["target_type", "target_id", "reason", "reporter", "status", "admin_note", "created_at", "resolved_at"]
    actions = ["mark_actioned", "mark_dismissed"]

    def has_add_permission(self, request: Any) -> bool:
        return False

    @admin.action(description=_("Mark as action taken"))
    def mark_actioned(self, request: Any, queryset: Any) -> None:
        run_for_each(
            self, request, queryset, lambda r: resolve_report(request.user, r.pk, Report.Status.ACTIONED, r.admin_note)
        )

    @admin.action(description=_("Dismiss"))
    def mark_dismissed(self, request: Any, queryset: Any) -> None:
        run_for_each(
            self, request, queryset, lambda r: resolve_report(request.user, r.pk, Report.Status.DISMISSED, r.admin_note)
        )
