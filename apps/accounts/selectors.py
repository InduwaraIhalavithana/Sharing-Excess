from typing import Any


def is_active_member(user: Any) -> bool:
    """Signed in, not deactivated and not suspended by the admin."""
    return bool(user is not None and user.is_authenticated and user.is_active and not user.is_suspended)
