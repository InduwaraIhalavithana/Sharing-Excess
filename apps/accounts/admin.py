from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from apps.accounts.models import User
from apps.accounts.moderation import suspend
from apps.core.admin import person, run_for_each


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm
    ordering = ["-date_joined"]
    list_display = ["who", "role_label", "district", "state", "date_joined"]
    list_filter = ["role", "is_active", "is_suspended", "district"]
    search_fields = ["email", "name", "phone"]
    readonly_fields = ["last_login", "date_joined"]
    fieldsets = [
        (None, {"fields": ["email", "password"]}),
        (_("Profile"), {"fields": ["name", "role", "district", "phone", "language"]}),
        (_("Status"), {"fields": ["is_active", "is_suspended"]}),
        (_("Dates"), {"fields": ["last_login", "date_joined"]}),
    ]
    actions = ["suspend_selected", "restore_selected"]
    add_fieldsets = [(None, {"classes": ["wide"], "fields": ["email", "name", "password1", "password2"]})]

    @display(description=_("name"), header=True, ordering="email")
    def who(self, obj):
        return person(obj.name, obj.email)

    @display(
        description=_("role"),
        ordering="role",
        label={"donor": "success", "recipient": "info", "ngo": "warning", "admin": "primary"},
    )
    def role_label(self, obj):
        return obj.role, obj.get_role_display()

    @display(description=_("status"), label={"on": "success", "suspended": "danger", "off": "warning"})
    def state(self, obj):
        if obj.is_suspended:
            return "suspended", _("Suspended")
        return ("on", _("Active")) if obj.is_active else ("off", _("Inactive"))

    def has_delete_permission(self, request, obj=None):
        # The admin account is protected; other accounts are removed through the privacy tools (Phase 6).
        return bool(obj and not obj.is_admin and request.user.is_superuser)

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        fields += ["is_active", "is_suspended"]  # changed only by the suspend and restore actions, which clean up
        if obj and obj.is_admin:
            fields += ["role"]
        return fields

    @admin.action(description=_("Suspend the selected accounts"))
    def suspend_selected(self, request, queryset):
        run_for_each(self, request, queryset, lambda u: suspend(request.user, u.pk, True))

    @admin.action(description=_("Restore the selected accounts"))
    def restore_selected(self, request, queryset):
        run_for_each(self, request, queryset, lambda u: suspend(request.user, u.pk, False))
