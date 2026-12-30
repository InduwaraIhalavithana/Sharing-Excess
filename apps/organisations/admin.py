from typing import Any

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import action, display

from apps.core.admin import person, run_for_each
from apps.organisations.models import NgoProfile
from apps.organisations.services import approve_ngo, reject_ngo


@admin.register(NgoProfile)
class NgoProfileAdmin(ModelAdmin):
    list_display = ["who", "status_label", "created_at", "reviewed_at"]
    list_select_related = ["user"]
    list_filter = ["status"]
    search_fields = ["org_name", "user__email"]
    readonly_fields = ["user", "status", "reviewed_at", "created_at"]
    fields = ["org_name", "description", "user", "status", "reject_reason", "reviewed_at", "created_at"]
    actions = ["approve_selected", "reject_selected"]
    actions_submit_line = ["approve_one", "reject_one"]  # type: ignore[assignment]  # unfold hints an empty tuple

    @display(description=_("organisation name"), header=True, ordering="org_name")
    def who(self, obj: NgoProfile) -> list[str]:
        return person(obj.org_name, obj.user.email)

    @display(
        description=_("status"),
        ordering="status",
        label={"pending": "warning", "approved": "success", "rejected": "danger"},
    )
    def status_label(self, obj: NgoProfile) -> tuple[str, str]:
        return obj.status, obj.get_status_display()

    # Buttons on a waiting organisation's own page. Unfold saves the form first, so a typed reason is used.
    def get_actions_submit_line(self, request: Any, object_id: Any) -> list[Any]:
        waiting = NgoProfile.objects.filter(pk=object_id, status=NgoProfile.Status.PENDING).exists()
        return super().get_actions_submit_line(request, object_id) if waiting else []

    @action(description=_("Approve"))
    def approve_one(self, request: Any, obj: NgoProfile) -> None:
        run_for_each(self, request, [obj], lambda p: approve_ngo(request.user, p.pk))

    @action(description=_("Reject"))
    def reject_one(self, request: Any, obj: NgoProfile) -> None:
        run_for_each(self, request, [obj], lambda p: reject_ngo(request.user, p.pk, p.reject_reason))

    def has_add_permission(self, request: Any) -> bool:
        return False  # NGOs sign up on the site

    @admin.action(description=_("Approve the selected organisations"))
    def approve_selected(self, request: Any, queryset: Any) -> None:
        run_for_each(self, request, queryset, lambda p: approve_ngo(request.user, p.pk))

    @admin.action(description=_("Reject the selected organisations (write the reason on each first)"))
    def reject_selected(self, request: Any, queryset: Any) -> None:
        run_for_each(self, request, queryset, lambda p: reject_ngo(request.user, p.pk, p.reject_reason))
