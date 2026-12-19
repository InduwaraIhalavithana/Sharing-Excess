from collections.abc import Callable, Iterable
from typing import Any

from allauth.account.admin import EmailAddressAdmin as BaseEmailAddressAdmin
from allauth.account.models import EmailAddress
from django.contrib import admin, messages
from django.contrib.auth.models import Group
from django.contrib.sites.admin import SiteAdmin as BaseSiteAdmin
from django.contrib.sites.models import Site
from django.db import models
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display

from apps.core.errors import DomainError
from apps.core.labels import action_label, type_label
from apps.core.models import AuditLog


class NamedFields(admin.options.BaseModelAdmin):
    """Unfold draws date-and-time pairs and table cells without a <label>; name those inputs for screen readers."""

    def formfield_for_dbfield(self, db_field: Any, request: Any, **kwargs: Any) -> Any:
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field is None:
            return field
        if isinstance(db_field, models.DateTimeField):
            for part, word in zip(getattr(field.widget, "widgets", []), [_("Date"), _("Time")], strict=False):
                part.attrs["aria-label"] = format_lazy("{}: {}", db_field.verbose_name, word)
        elif db_field.name == "position":
            field.widget.attrs["aria-label"] = db_field.verbose_name
        return field


def run_for_each(modeladmin: Any, request: Any, objects: Iterable[Any], action: Callable[[Any], Any]) -> None:
    """Run a service for each selected record; report how many worked and why any did not."""
    done = 0
    for obj in objects:
        try:
            action(obj)
            done += 1
        except DomainError as exc:
            modeladmin.message_user(request, f"{obj}: {exc.message}", messages.ERROR)
    if done:
        modeladmin.message_user(request, _("Done: %(count)s.") % {"count": done}, messages.SUCCESS)


def person(name: str, email: str) -> list[str]:
    """A two-line table cell with an initial: who it is, and their address."""
    return [name or email, email if name else "", (name or email)[:1].upper()]


class ActionFilter(admin.SimpleListFilter):
    title = _("action")
    parameter_name = "action"

    def lookups(self, request: Any, model_admin: Any) -> list[tuple[str, str]]:
        codes = model_admin.get_queryset(request).order_by("action").values_list("action", flat=True).distinct()
        return [(code, action_label(code)) for code in codes]

    def queryset(self, request: Any, queryset: Any) -> Any:
        return queryset.filter(action=self.value()) if self.value() else queryset


class TargetFilter(admin.SimpleListFilter):
    title = _("record type")
    parameter_name = "target_type"

    def lookups(self, request: Any, model_admin: Any) -> list[tuple[str, str]]:
        names = model_admin.get_queryset(request).order_by("target_type").values_list("target_type", flat=True)
        return [(name, type_label(name)) for name in names.distinct()]

    def queryset(self, request: Any, queryset: Any) -> Any:
        return queryset.filter(target_type=self.value()) if self.value() else queryset


@admin.register(AuditLog)
class AuditLogAdmin(ModelAdmin):
    list_display = ["created_at", "actor", "what", "kind", "target_repr"]
    list_filter = [ActionFilter, TargetFilter]
    search_fields = ["target_repr", "action", "actor__email"]
    date_hierarchy = "created_at"
    fields = ["created_at", "actor", "what", "kind", "target_repr", "target_id", "detail"]
    readonly_fields = ["what", "kind", "created_at"]

    @display(description=_("action"), ordering="action")
    def what(self, obj: AuditLog) -> str:
        return action_label(obj.action)

    @display(description=_("record type"), ordering="target_type")
    def kind(self, obj: AuditLog) -> str:
        return type_label(obj.target_type)

    def has_add_permission(self, request: Any) -> bool:
        return False

    def has_change_permission(self, request: Any, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: Any, obj: Any = None) -> bool:
        return False


# Django's and allauth's own admin pages, given the same look as the rest of the panel. Groups are dropped: roles
# come from the account itself, and the page listed Django's permission names, which only exist in English.
for model in (Group, Site, EmailAddress):
    admin.site.unregister(model)


@admin.register(Site)
class SiteAdmin(BaseSiteAdmin, ModelAdmin):
    pass


@admin.register(EmailAddress)
class EmailAddressAdmin(BaseEmailAddressAdmin, ModelAdmin):
    """A read-only list: addresses are attached and confirmed by the account owner, never by the admin."""

    actions = None

    def has_add_permission(self, request: Any) -> bool:
        return False

    def has_change_permission(self, request: Any, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: Any, obj: Any = None) -> bool:
        return False
