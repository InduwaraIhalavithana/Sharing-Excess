from typing import Any

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin

from apps.core.admin import run_for_each
from apps.organisations.models import NgoProfile
from apps.organisations.services import approve_ngo, reject_ngo


@admin.register(NgoProfile)
class NgoProfileAdmin(ModelAdmin):
    list_display = ["org_name", "user", "status", "created_at", "reviewed_at"]
    list_filter = ["status"]
    search_fields = ["org_name", "user__email"]
    readonly_fields = ["user", "status", "reviewed_at", "created_at"]
    fields = ["org_name", "description", "user", "status", "reject_reason", "reviewed_at", "created_at"]
    actions = ["approve_selected", "reject_selected"]

    def has_add_permission(self, request: Any) -> bool:
        return False  # NGOs sign up on the site

    @admin.action(description=_("Approve the selected organisations"))
    def approve_selected(self, request: Any, queryset: Any) -> None:
        run_for_each(self, request, queryset, lambda p: approve_ngo(request.user, p.pk))

    @admin.action(description=_("Reject the selected organisations (write the reason on each first)"))
    def reject_selected(self, request: Any, queryset: Any) -> None:
        run_for_each(self, request, queryset, lambda p: reject_ngo(request.user, p.pk, p.reject_reason))
