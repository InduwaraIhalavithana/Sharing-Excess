"""Actions that cannot be undone carry `confirm=yes`, sent only by the button inside the confirm box
(templates/partials/confirm.html). Without it the server changes nothing."""

from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _

NOT_CONFIRMED = _("Nothing was changed. Confirm the action first.")


def confirmed(request: HttpRequest) -> bool:
    return request.POST.get("confirm") == "yes"
