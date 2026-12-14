from typing import Any

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.core.admin import run_for_each
from apps.feedback.models import Feedback
from apps.feedback.services import reopen, reply


@admin.register(Feedback)
class FeedbackAdmin(ModelAdmin):
    list_display = ["__str__", "author", "rating", "status_label", "created_at"]

    @display(
        description=_("status"),
        ordering="status",
        label={"open": "warning", "resolved": "success"},
    )
    def status_label(self, obj: Any) -> tuple[str, str]:
        return obj.status, obj.get_status_display()

    list_filter = ["status", "rating"]
    search_fields = ["comment", "author__email"]
    fields = ["author", "request", "rating", "comment", "image", "admin_reply", "status", "created_at", "replied_at"]
    readonly_fields = ["author", "request", "rating", "comment", "image", "status", "created_at", "replied_at"]
    actions = ["reopen_selected"]

    def has_add_permission(self, request: Any) -> bool:
        return False

    def save_model(self, request: Any, obj: Feedback, form: Any, change: bool) -> None:
        # Writing a reply answers the feedback through the service (logged, and the author is notified).
        if change and "admin_reply" in form.changed_data and obj.admin_reply.strip():
            reply(request.user, obj.pk, obj.admin_reply)

    @admin.action(description=_("Reopen"))
    def reopen_selected(self, request: Any, queryset: Any) -> None:
        run_for_each(self, request, queryset, lambda f: reopen(request.user, f.pk))
