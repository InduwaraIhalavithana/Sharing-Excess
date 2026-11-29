from allauth.account.adapter import DefaultAccountAdapter

from apps.accounts.models import User


class AccountAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request) -> bool:
        return True

    def save_user(self, request, user: User, form, commit=True):
        # Sign-up never creates staff or admins, whatever is posted.
        user.is_staff = False
        user.is_superuser = False
        return super().save_user(request, user, form, commit=commit)

    def can_delete_email(self, email_address) -> bool:
        return False

    def is_ajax(self, request) -> bool:
        return False
