from django.http import HttpRequest

from apps.notifications.services import unread_count


def unread(request: HttpRequest) -> dict[str, int]:
    """The bell's count on every page for signed-in people (one small indexed query)."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    return {"unread_notifications": unread_count(user)}
