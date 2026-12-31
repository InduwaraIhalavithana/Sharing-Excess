from typing import Any

from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display

from apps.core.admin import NamedFields, run_for_each
from apps.events.models import CommunityEvent, EventImage, EventSignup, EventSubscriber
from apps.events.services import cancel_event, delete_event


class EventImageInline(NamedFields, TabularInline):  # type: ignore[misc]  # unfold and Django hint formfield_overrides differently
    model = EventImage
    extra = 0


class EventSignupInline(TabularInline):
    model = EventSignup
    extra = 0
    fields = ["user", "created_at"]
    readonly_fields = ["user", "created_at"]
    can_delete = False


@admin.register(CommunityEvent)
class CommunityEventAdmin(NamedFields, ModelAdmin):
    list_display = ["title", "owner", "type", "district", "starts_at", "capacity", "status_label"]

    @display(
        description=_("status"),
        ordering="status",
        label={"published": "success", "cancelled": "danger"},
    )
    def status_label(self, obj: Any) -> tuple[str, str]:
        return obj.status, obj.get_status_display()

    list_filter = ["status", "type", "district"]
    search_fields = ["title", "owner__email", "location"]
    date_hierarchy = "starts_at"
    readonly_fields = ["status", "created_at", "updated_at"]
    exclude = ["point"]
    inlines = [EventImageInline, EventSignupInline]
    actions = ["cancel_selected"]

    def has_add_permission(self, request: Any) -> bool:
        return False  # NGOs publish events on the site

    @admin.action(description=_("Cancel the selected events"))
    def cancel_selected(self, request: Any, queryset: Any) -> None:
        run_for_each(self, request, queryset, lambda e: cancel_event(request.user, e.pk))

    def delete_model(self, request: Any, obj: CommunityEvent) -> None:
        delete_event(request.user, obj.pk)

    def delete_queryset(self, request: Any, queryset: Any) -> None:
        for event in queryset:
            delete_event(request.user, event.pk)


@admin.register(EventSubscriber)
class EventSubscriberAdmin(ModelAdmin):
    list_display = ["email", "created_at", "confirmed_at"]
    readonly_fields = ["confirmed_at"]  # only the person at the address can confirm it
    search_fields = ["email"]
