from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from apps.accounts.models import User
from apps.accounts.services import set_suspended
from apps.core.admin import run_for_each


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm
    ordering = ["-date_joined"]
    list_display = ["email", "name", "role", "district", "is_active", "is_suspended", "date_joined"]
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

    def has_delete_permission(self, request, obj=None):
        # The admin account is protected; other accounts are removed through the privacy tools (Phase 6).
        return bool(obj and not obj.is_admin and request.user.is_superuser)

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj and obj.is_admin:
            fields += ["role", "is_active", "is_suspended"]
        return fields

    @admin.action(description=_("Suspend the selected accounts"))
    def suspend_selected(self, request, queryset):
        run_for_each(self, request, queryset, lambda u: set_suspended(request.user, u.pk, True))

    @admin.action(description=_("Restore the selected accounts"))
    def restore_selected(self, request, queryset):
        run_for_each(self, request, queryset, lambda u: set_suspended(request.user, u.pk, False))
