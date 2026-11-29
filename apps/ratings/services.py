from django.db import IntegrityError, transaction
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.core.errors import Conflict, DomainError, NotFound
from apps.core.events import emit
from apps.ratings.models import Rating
from apps.requests.models import FoodRequest


@transaction.atomic
def rate(rater: User, request_id: int, score: int, comment: str = "") -> Rating:
    request = FoodRequest.objects.select_related("listing").filter(pk=request_id).first()
    if request is None:
        raise NotFound(_("Request not found."))
    if rater.pk == request.recipient_id:
        ratee_id = request.listing.donor_id
    elif rater.pk == request.listing.donor_id:
        ratee_id = request.recipient_id
    else:
        raise NotFound(_("Request not found."))
    if request.status != FoodRequest.Status.COMPLETED:
        raise DomainError(_("You can rate once the handover is marked completed."))
    if not isinstance(score, int) or not 1 <= score <= 5:
        raise DomainError(_("Choose 1 to 5 stars."))
    try:
        with transaction.atomic():
            rating = Rating.objects.create(
                request=request, rater=rater, ratee_id=ratee_id, score=score, comment=comment.strip()[:1000]
            )
    except IntegrityError:
        raise Conflict(_("You have already rated this handover.")) from None
    emit("rating_received", rating_id=rating.pk)
    return rating
