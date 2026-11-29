from typing import Any

from django.contrib import admin
from unfold.admin import ModelAdmin

from apps.requests.models import FoodRequest


@admin.register(FoodRequest)
class FoodRequestAdmin(ModelAdmin):
    """Read only: requests change through the donor's and recipient's actions, which keep the stock right."""

    list_display = ["listing", "recipient", "quantity", "status", "created_at"]
    list_filter = ["status"]
    search_fields = ["listing__title", "recipient__email", "recipient__name"]
    date_hierarchy = "created_at"

    def has_add_permission(self, request: Any) -> bool:
        return False

    def has_change_permission(self, request: Any, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: Any, obj: Any = None) -> bool:
        return False
