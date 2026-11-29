from typing import Any

from django.contrib import admin
from unfold.admin import ModelAdmin

from apps.ratings.models import Rating


@admin.register(Rating)
class RatingAdmin(ModelAdmin):
    list_display = ["ratee", "rater", "score", "created_at"]
    list_filter = ["score"]
    search_fields = ["ratee__email", "rater__email", "comment"]
    readonly_fields = ["request", "rater", "ratee", "score", "created_at"]

    def has_add_permission(self, request: Any) -> bool:
        return False
