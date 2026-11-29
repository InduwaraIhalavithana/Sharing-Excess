from typing import Any

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline

from apps.core.admin import run_for_each
from apps.listings.models import Listing, ListingImage
from apps.listings.services import delete_listing
from apps.requests.services import close_listing


class ListingImageInline(TabularInline):
    model = ListingImage
    extra = 0


@admin.register(Listing)
class ListingAdmin(ModelAdmin):
    list_display = [
        "title",
        "donor",
        "district",
        "category",
        "quantity_available",
        "quantity_total",
        "status",
        "expires_at",
    ]
    list_filter = ["status", "category", "district"]
    search_fields = ["title", "donor__email", "donor__name", "area"]
    date_hierarchy = "created_at"
    inlines = [ListingImageInline]
    readonly_fields = ["quantity_total", "quantity_available", "status", "public_point", "created_at", "updated_at"]
    actions = ["close_selected"]

    def has_add_permission(self, request: Any) -> bool:
        return False  # donors post food on the site

    @admin.action(description=_("Close the selected listings"))
    def close_selected(self, request: Any, queryset: Any) -> None:
        reason = str(_("Closed by the admin."))
        run_for_each(self, request, queryset, lambda x: close_listing(request.user, x.pk, reason))

    def delete_model(self, request: Any, obj: Listing) -> None:
        delete_listing(request.user, obj.pk)

    def delete_queryset(self, request: Any, queryset: Any) -> None:
        for listing in queryset:
            delete_listing(request.user, listing.pk)
