from django.core.files.uploadedfile import UploadedFile
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.accounts.selectors import is_active_member
from apps.core.errors import Conflict, DomainError, NotAllowed, NotFound
from apps.core.events import emit
from apps.core.images import to_webp
from apps.core.services import audit
from apps.feedback.models import Feedback
from apps.requests.models import FoodRequest

MAX_COMMENT = 3000


def submit_feedback(
    author: User,
    comment: str,
    *,
    rating: int | None = None,
    request_id: int | None = None,
    image: UploadedFile | None = None,
) -> Feedback:
    if not is_active_member(author):
        raise NotAllowed(_("Sign in to send feedback."))
    if author.is_admin:
        raise NotAllowed(_("The admin reads feedback and does not send it."))
    comment = comment.strip()
    if not comment:
        raise DomainError(_("Write your feedback."))
    if len(comment) > MAX_COMMENT:
        raise DomainError(_("Keep it to %(count)s characters or fewer.") % {"count": MAX_COMMENT})
    if rating is not None and not 1 <= rating <= 5:
        raise DomainError(_("Choose 1 to 5 stars."))
    request = None
    if request_id is not None:
        request = (
            FoodRequest.objects.filter(pk=request_id).filter(Q(recipient=author) | Q(listing__donor=author)).first()
        )
        if request is None:
            raise NotFound(_("Request not found."))
        if request.status != FoodRequest.Status.COMPLETED:
            raise DomainError(_("Feedback can only be about a completed handover."))
    try:
        with transaction.atomic():
            feedback = Feedback.objects.create(
                author=author,
                comment=comment,
                rating=rating,
                request=request,
                image=to_webp(image, 1600) if image else "",
            )
    except IntegrityError:
        raise Conflict(_("You have already sent feedback about this handover.")) from None
    emit("feedback_received", feedback_id=feedback.pk)
    return feedback


@transaction.atomic
def reply(admin: User, feedback_id: int, text: str) -> Feedback:
    if not admin.is_admin:
        raise NotAllowed(_("Only the admin can do this."))
    text = text.strip()
    if not text:
        raise DomainError(_("Write a reply."))
    feedback = Feedback.objects.select_for_update().filter(pk=feedback_id).first()
    if feedback is None:
        raise NotFound(_("Feedback not found."))
    feedback.admin_reply = text
    feedback.status = Feedback.Status.RESOLVED
    feedback.replied_at = timezone.now()
    feedback.save()
    audit(admin, "feedback.reply", feedback)
    emit("feedback_replied", feedback_id=feedback.pk)
    return feedback


@transaction.atomic
def reopen(admin: User, feedback_id: int) -> Feedback:
    if not admin.is_admin:
        raise NotAllowed(_("Only the admin can do this."))
    feedback = Feedback.objects.select_for_update().filter(pk=feedback_id).first()
    if feedback is None:
        raise NotFound(_("Feedback not found."))
    feedback.status = Feedback.Status.OPEN
    feedback.admin_reply = ""
    feedback.replied_at = None
    feedback.save()
    audit(admin, "feedback.reopen", feedback)
    return feedback
