from typing import Any

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.requests.models import FoodRequest


@admin.register(FoodRequest)
class FoodRequestAdmin(ModelAdmin):
    """Read only: requests change through the donor's and recipient's actions, which keep the stock right."""

    list_display = ["listing", "recipient", "quantity", "status_label", "created_at"]

    @display(
        description=_("status"),
        ordering="status",
        label={
            "pending": "warning",
            "accepted": "info",
            "collected": "info",
            "completed": "success",
            "declined": "danger",
            "no_show": "danger",
        },
    )
    def status_label(self, obj: Any) -> tuple[str, str]:
        return obj.status, obj.get_status_display()

    list_filter = ["status"]
    exclude = ["answer_reminded_at", "pickup_reminded_at"]
    search_fields = ["listing__title", "recipient__email", "recipient__name"]
    date_hierarchy = "created_at"

    def has_add_permission(self, request: Any) -> bool:
        return False

    def has_change_permission(self, request: Any, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: Any, obj: Any = None) -> bool:
        return False
