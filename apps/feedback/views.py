from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _

from apps.accounts.typing import AuthedRequest
from apps.core.errors import DomainError
from apps.feedback.models import Feedback
from apps.feedback.services import submit_feedback


@login_required
def feedback(request: AuthedRequest) -> HttpResponse:
    error = ""
    data = {"comment": "", "rating": ""}
    if request.method == "POST":
        data = {"comment": request.POST.get("comment", ""), "rating": request.POST.get("rating", "")}
        try:
            rating = int(data["rating"]) if data["rating"] else None
            request_id = int(request.POST["request_id"]) if request.POST.get("request_id") else None
            submit_feedback(
                request.user,
                data["comment"],
                rating=rating,
                request_id=request_id,
                image=request.FILES.get("image"),
            )
        except ValueError:
            error = _("Choose 1 to 5 stars.")
        except DomainError as exc:
            error = str(exc.message)
        else:
            messages.success(request, _("Thank you. The admin reads every message and replies here."))
            return redirect("feedback:home")
    sent = Feedback.objects.filter(author=request.user).select_related("request__listing")
    return render(
        request,
        "feedback/home.html",
        {"sent": sent, "error": error, "data": data, "request_id": request.GET.get("request", "")},
    )
