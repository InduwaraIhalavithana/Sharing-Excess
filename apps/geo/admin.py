from django.contrib import admin
from unfold.admin import ModelAdmin

from apps.geo.models import District


@admin.register(District)
class DistrictAdmin(ModelAdmin):
    list_display = ["name", "name_si", "name_ta"]
    search_fields = ["name", "name_si", "name_ta"]
    fields = ["name", "name_si", "name_ta", "neighbours"]  # the map shapes are data, not something to edit
    readonly_fields = ["name", "neighbours"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
