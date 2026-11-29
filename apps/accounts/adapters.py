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

    def send_mail(self, template_prefix: str, email: str, context: dict) -> None:
        """Sign-up and sign-in codes go through the background email queue, like every other email, so a slow
        mail server never holds up the page. The message is rendered here, in the person's language."""
        from apps.notifications.tasks import send_email

        message = self.render_mail(template_prefix, email, context)
        html = next((body for body, kind in getattr(message, "alternatives", []) if kind == "text/html"), "")
        send_email.delay(email, message.subject, message.body, html)
