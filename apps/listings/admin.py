from typing import Any

from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display

from apps.core.admin import NamedFields, run_for_each
from apps.listings.models import Listing, ListingImage
from apps.listings.services import delete_listing
from apps.requests.services import close_listing


class ListingImageInline(NamedFields, TabularInline):  # type: ignore[misc]  # unfold and Django hint formfield_overrides differently
    model = ListingImage
    extra = 0
    exclude = ["thumbnail"]


@admin.register(Listing)
class ListingAdmin(NamedFields, ModelAdmin):
    list_display = ["what", "district", "category", "stock", "status_label", "expires_at"]
    list_select_related = ["donor", "district"]
    list_before_template = "admin_se/status_chips.html"  # type: ignore[assignment]  # unfold hints None only
    list_filter = ["status", "category", "district"]
    search_fields = ["title", "donor__email", "donor__name", "area"]
    date_hierarchy = "created_at"
    inlines = [ListingImageInline]
    readonly_fields = ["quantity_total", "quantity_available", "status", "created_at", "updated_at"]
    exclude = ["pickup_point", "public_point"]  # map points: donors set them on the site
    actions = ["close_selected"]

    @display(description=_("food"), header=True, ordering="title")
    def what(self, obj: Listing) -> list[str]:
        return [obj.title, obj.donor.name or obj.donor.email]

    @display(description=_("quantity left"), ordering="quantity_available")
    def stock(self, obj: Listing) -> str:
        left, total = f"{obj.quantity_available.normalize():f}", f"{obj.quantity_total.normalize():f}"
        return format_html(
            '<span class="adm-stock">{} / {}<progress class="adm-bar" max="{}" value="{}"></progress></span>',
            left,
            total,
            total,
            left,
        )

    @display(
        description=_("status"),
        ordering="status",
        label={"active": "success", "sold_out": "warning", "expired": "danger", "closed": "info"},
    )
    def status_label(self, obj: Listing) -> tuple[str, str]:
        return obj.status, obj.get_status_display()

    def changelist_view(self, request: Any, extra_context: Any = None) -> Any:
        counts = dict(Listing.objects.values_list("status").annotate(n=Count("pk")))
        current = request.GET.get("status__exact", "")
        chips = [{"label": _("All"), "count": sum(counts.values()), "query": "?", "current": not current}]
        chips += [
            {"label": s.label, "count": counts.get(s, 0), "query": f"?status__exact={s}", "current": current == s}
            for s in Listing.Status
        ]
        return super().changelist_view(request, {**(extra_context or {}), "adm_chips": chips})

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
