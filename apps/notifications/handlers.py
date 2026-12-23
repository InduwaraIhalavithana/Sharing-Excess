"""In-app notifications for domain events (Observer). Email and browser push join these handlers in Phase 5."""

from typing import Any

from apps.accounts.models import User
from apps.core.events import subscribe
from apps.events.models import EventSignup
from apps.feedback.models import Feedback
from apps.listings.models import Listing
from apps.listings.services import format_quantity
from apps.notifications.services import notify
from apps.organisations.models import NgoProfile
from apps.ratings.models import Rating
from apps.requests.models import FoodRequest

REQUESTS_LINK = "/requests/"


def display_name(user: Any) -> str:
    profile = NgoProfile.objects.filter(user_id=user.pk).only("org_name").first()
    return profile.org_name if profile else user.name


def _request_params(request: FoodRequest) -> dict[str, Any]:
    listing = request.listing
    # The request's number lets account deletion find these rows later, whatever the title or name is by then.
    qty = format_quantity(request.quantity)
    return {"food": listing.title, "qty": qty, "unit": listing.unit, "request_id": request.pk}


def _load(request_id: int) -> FoodRequest:
    return FoodRequest.objects.select_related("listing__donor", "recipient").get(pk=request_id)


@subscribe("request_created")
def on_request_created(request_id: int, **_: Any) -> None:
    request = _load(request_id)
    notify(
        request.listing.donor,
        "request_created",
        REQUESTS_LINK,
        who=display_name(request.recipient),
        **_request_params(request),
    )


@subscribe("request_accepted")
@subscribe("request_expired")
@subscribe("request_no_show")
def on_answer(request_id: int, status: str, **_: Any) -> None:
    request = _load(request_id)
    notify(request.recipient, f"request_{status}", REQUESTS_LINK, **_request_params(request))


@subscribe("request_declined")
def on_declined(request_id: int, **_: Any) -> None:
    request = _load(request_id)
    notify(
        request.recipient, "request_declined", REQUESTS_LINK, reason=request.decline_reason, **_request_params(request)
    )


@subscribe("request_cancelled")
@subscribe("request_collected")
@subscribe("request_completed")
def on_handover_step(request_id: int, status: str, actor: str = "", **_: Any) -> None:
    request = _load(request_id)
    by_recipient = actor == "recipient"
    other = request.listing.donor if by_recipient else request.recipient
    me = request.recipient if by_recipient else request.listing.donor
    notify(other, f"request_{status}", REQUESTS_LINK, who=display_name(me), **_request_params(request))


@subscribe("listing_removed")
def on_listing_removed(listing_id: int, reason: str = "", **_: Any) -> None:
    listing = Listing.objects.select_related("donor").get(pk=listing_id)
    notify(listing.donor, "listing_removed", "", food=listing.title, reason=reason)


@subscribe("ngo_approved")
@subscribe("ngo_rejected")
def on_ngo_decision(profile_id: int, **_: Any) -> None:
    profile = NgoProfile.objects.select_related("user").get(pk=profile_id)
    notify(profile.user, f"ngo_{profile.status}", "", reason=profile.reject_reason)


@subscribe("event_cancelled")
def on_event_cancelled(event_id: int, **_: Any) -> None:
    for signup in EventSignup.objects.filter(event_id=event_id).select_related("event", "user"):
        notify(signup.user, "event_cancelled", "", event=signup.event.title)


@subscribe("event_changed")
def on_event_changed(event_id: int, **_: Any) -> None:
    for signup in EventSignup.objects.filter(event_id=event_id).select_related("event", "user"):
        notify(signup.user, "event_changed", f"/events/{event_id}/", event=signup.event.title)


# A deleted record is gone by the time these run, so the event carries what the message needs.
@subscribe("event_deleted")
def on_event_deleted(title: str, people: list[int], **_: Any) -> None:
    for user in User.objects.filter(pk__in=people):
        notify(user, "event_cancelled", "", event=title)


@subscribe("listing_deleted")
def on_listing_deleted(food: str, people: list[int], **_: Any) -> None:
    for user in User.objects.filter(pk__in=people):
        notify(user, "food_removed", "", food=food)


@subscribe("pickup_changed")
def on_pickup_changed(listing_id: int, **_: Any) -> None:
    accepted = FoodRequest.objects.filter(listing_id=listing_id, status=FoodRequest.Status.ACCEPTED)
    for request in accepted.select_related("listing", "recipient"):
        notify(request.recipient, "pickup_changed", f"/requests/{request.pk}/", food=request.listing.title)


@subscribe("rating_received")
def on_rating(rating_id: int, **_: Any) -> None:
    rating = Rating.objects.select_related("request__listing", "ratee").get(pk=rating_id)
    notify(rating.ratee, "rating_received", "", stars=rating.score, food=rating.request.listing.title)


@subscribe("feedback_replied")
def on_feedback_replied(feedback_id: int, **_: Any) -> None:
    feedback = Feedback.objects.select_related("author").get(pk=feedback_id)
    notify(feedback.author, "feedback_replied", "")


# ---------- Phase 5: background work for new food, stock changes and new events ----------


@subscribe("listing_created")
def on_listing_created(listing_id: int, **_: Any) -> None:
    from apps.notifications.tasks import fan_out_alerts

    fan_out_alerts.delay(listing_id)


@subscribe("stock_changed")
def on_stock_changed(listing_id: int, **_: Any) -> None:
    from apps.notifications.tasks import broadcast_stock

    broadcast_stock.delay(listing_id)


@subscribe("event_email_requested")
def on_event_email_requested(email: str, lang: str, **_: Any) -> None:
    from apps.notifications.tasks import send_subscription_confirmation

    send_subscription_confirmation.delay(email, lang)


@subscribe("event_published")
def on_event_published(event_id: int, **_: Any) -> None:
    from apps.notifications.tasks import email_event_subscribers

    email_event_subscribers.delay(event_id)
