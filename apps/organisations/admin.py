from django.contrib import admin
from unfold.admin import ModelAdmin

from apps.organisations.models import NgoProfile


@admin.register(NgoProfile)
class NgoProfileAdmin(ModelAdmin):
    list_display = ["org_name", "user", "status", "created_at"]
    list_filter = ["status"]
    search_fields = ["org_name", "user__email"]
