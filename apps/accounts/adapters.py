import hashlib
from typing import Any
from urllib.parse import urlsplit

from allauth.account.adapter import DefaultAccountAdapter
from allauth.core.internal import ratelimit
from allauth.core.internal.ratelimit import get_ip
from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from apps.accounts.models import User

# Failed sign-ins. The stricter limit (`login_failed` in settings) counts one address trying one email, so a stranger
# who knows your email blocks only themselves. This looser ceiling counts that email from anywhere, which stops a
# spread-out guessing attack but takes many addresses to reach.
EMAIL_CEILING = {"login_failed_email": "100/h/key"}
BLOCKED_NOTICE_SECONDS = 3600  # tell the owner at most once an hour


class AccountAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request) -> bool:
        return True

    def save_user(self, request, user: User, form, commit=True):
        # Sign-up never creates staff or admins, whatever is posted.
        user.is_staff = False
        user.is_superuser = False
        return super().save_user(request, user, form, commit=commit)

    def _get_login_attempts_cache_key(self, request, **credentials: Any) -> str:
        """The failed-sign-in counter is per address and email, not per email alone (A2-H2)."""
        return f"{super()._get_login_attempts_cache_key(request, **credentials)}:{get_ip(request)}"

    def _email_ceiling_key(self, request, **credentials: Any) -> str:
        return super()._get_login_attempts_cache_key(request, **credentials)

    def pre_authenticate(self, request, **credentials: Any) -> None:
        self._ceiling_usage = None
        try:
            super().pre_authenticate(request, **credentials)
        except ValidationError:
            self._tell_owner(credentials)
            raise
        usage = ratelimit.consume(
            request,
            app="allauth.account",
            action="login_failed_email",
            config=EMAIL_CEILING,
            key=self._email_ceiling_key(request, **credentials),
        )
        if not usage:
            self._rollback_login_failed_rl_usage()
            raise self.validation_error("too_many_login_attempts")
        self._ceiling_usage = usage

    def _rollback_login_failed_rl_usage(self) -> None:
        super()._rollback_login_failed_rl_usage()
        usage = getattr(self, "_ceiling_usage", None)
        if usage:
            usage.rollback()

    def _tell_owner(self, credentials: dict[str, Any]) -> None:
        """One notice an hour to the account's owner that sign-in from some device was paused."""
        email = str(credentials.get("email", credentials.get("username", ""))).strip().lower()
        user = User.objects.filter(email=email, is_active=True).first() if email else None
        if user is None:
            return
        if not cache.add(f"signin-blocked:{hashlib.sha256(email.encode()).hexdigest()}", 1, BLOCKED_NOTICE_SECONDS):
            return
        from apps.notifications.services import notify

        notify(user, "signin_blocked", "/settings/")

    def can_delete_email(self, email_address) -> bool:
        return False

    def is_ajax(self, request) -> bool:
        return False

    def send_mail(self, template_prefix: str, email: str, context: dict) -> None:
        """Sign-up codes go through the background email queue, like every other email, so a slow
        mail server never holds up the page. The message is rendered here, in the person's language."""
        from apps.notifications.tasks import send_email

        # What allauth's own send_mail adds for its templates. The site comes from the settings, not the database's
        # Site record, which still says example.com.
        site = {"name": _("Sharing Excess"), "domain": urlsplit(settings.SITE_URL).netloc}
        message = self.render_mail(template_prefix, email, {"email": email, "current_site": site, **context})
        html = next((body for body, kind in getattr(message, "alternatives", []) if kind == "text/html"), "")
        send_email.delay(email, message.subject, message.body, html)
