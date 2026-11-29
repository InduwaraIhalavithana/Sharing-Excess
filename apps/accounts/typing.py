from django.http import HttpRequest

from apps.accounts.models import User


class AuthedRequest(HttpRequest):
    """The request of a view behind @login_required: request.user is always a real User."""

    user: User
