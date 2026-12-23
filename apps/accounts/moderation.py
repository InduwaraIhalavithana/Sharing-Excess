"""Admin moderation that reaches across apps. It is kept out of `services` because it uses the food and event
services, which in turn use account selectors."""

from django.db import transaction
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.accounts.services import set_suspended
from apps.events.models import CommunityEvent
from apps.events.services import cancel_event
from apps.listings.models import Listing
from apps.requests.models import FoodRequest
from apps.requests.services import change_status, close_listing


@transaction.atomic
def suspend(admin: User, user_id: int, suspended: bool) -> User:
    """Suspend or restore an account (A2-H1). Suspending also takes the person's open food and published events off
    the site: unanswered requests are declined and attendees are told, while handovers already accepted carry on.
    Food they asked for and nobody has answered yet goes back on offer, and the donor is told. Restoring the
    account does not bring any of it back; the person posts again."""
    user = set_suspended(admin, user_id, suspended)
    if suspended:
        reason = str(_("The account was suspended."))
        open_listings = Listing.objects.filter(donor=user, status__in=[Listing.Status.ACTIVE, Listing.Status.SOLD_OUT])
        waiting = FoodRequest.objects.filter(recipient=user, status=FoodRequest.Status.PENDING)
        for request_id in list(waiting.values_list("pk", flat=True)):
            change_status(user, request_id, FoodRequest.Status.CANCELLED, reason)
        for listing_id in list(open_listings.values_list("pk", flat=True)):
            close_listing(admin, listing_id, reason)
        published = CommunityEvent.objects.filter(owner=user, status=CommunityEvent.Status.PUBLISHED)
        for event_id in list(published.values_list("pk", flat=True)):
            cancel_event(admin, event_id)
    return user
