from typing import Any

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.notifications.kinds import KINDS, render
from apps.notifications.models import Notification


@admin.register(Notification)
class NotificationAdmin(ModelAdmin):
    list_display = ["user", "message", "created_at", "read_at"]
    search_fields = ["user__email"]
    fields = ["user", "message", "link", "created_at", "read_at"]
    readonly_fields = ["message", "created_at"]

    @display(description=_("message"), ordering="kind")
    def message(self, obj: Notification) -> str:
        return render(obj.kind, obj.params).title if obj.kind in KINDS else obj.kind

    def has_add_permission(self, request: Any) -> bool:
        return False

    def has_change_permission(self, request: Any, obj: Any = None) -> bool:
        return False
