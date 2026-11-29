from allauth.mfa.utils import is_mfa_enabled
from django.contrib import messages
from django.shortcuts import redirect
from django.utils.translation import gettext as _


class AdminRequiresMfaMiddleware:
    """The admin panel only opens for staff who have set up an authenticator app (two-step sign-in)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        path = request.path_info
        if (
            user is not None
            and user.is_authenticated
            and user.is_staff
            and "/admin/" in path
            and not is_mfa_enabled(user)
        ):
            messages.warning(request, _("Set up two-step sign-in before opening the admin panel."))
            return redirect("mfa_activate_totp")
        return self.get_response(request)
