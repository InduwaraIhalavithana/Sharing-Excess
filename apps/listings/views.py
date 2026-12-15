"""Find food (list and map) and the listing page with its request form.

Every page works without JavaScript; HTMX swaps only the results when a filter changes and keeps the address in
sync, so the language switch and the back button keep the filters.
"""

import json
import uuid
from dataclasses import dataclass, field

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.gis.geos import Point
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_POST, require_safe

from apps.accounts.typing import AuthedRequest
from apps.core.confirm import NOT_CONFIRMED, confirmed
from apps.core.errors import DomainError
from apps.core.ratelimit import allow
from apps.core.safe_input import ascii_int
from apps.geo.models import District
from apps.listings import selectors
from apps.listings.feed_cache import feed_version
from apps.listings.forms import LOCAL_INPUT, ListingEditForm, ListingForm
from apps.listings.models import ESSENTIALS, FOOD, Category, Fulfilment, Listing, grouped_categories
from apps.listings.services import add_image, create_listing, remove_image, update_listing
from apps.organisations.selectors import can_request_food
from apps.privacy import services as privacy
from apps.ratings.selectors import summary_for
from apps.requests.machine import SHARED
from apps.requests.models import FoodRequest
from apps.requests.selectors import contact_for
from apps.requests.services import change_status, close_listing, create_request

PER_PAGE = 24
MAP_LIMIT = 400
RADII = (5, 10, 25, 50, 100)


@dataclass
class Filters:
    near: District | None = None
    point: Point | None = None
    radius: int | None = None
    categories: list[str] = field(default_factory=list)
    fulfilment: str = ""
    query: str = ""
    view: str = "list"
    kind: str = ""  # "food", "essentials" or "" for everything

    @classmethod
    def from_request(cls, request: HttpRequest) -> "Filters":
        get = request.GET
        f = cls(view="map" if get.get("view") == "map" else "list", query=get.get("q", "").strip()[:80])
        f.categories = [c for c in get.getlist("category") if c in Category.values]
        f.kind = get.get("kind", "") if get.get("kind") in ("food", "essentials") else ""
        f.fulfilment = get.get("fulfilment", "") if get.get("fulfilment") in Fulfilment.values else ""
        try:
            lat, lng = float(get.get("lat", "")), float(get.get("lng", ""))
            if 5.5 <= lat <= 10.2 and 79.3 <= lng <= 82.2:  # Sri Lanka, with a margin
                f.point = Point(round(lng, 3), round(lat, 3), srid=4326)  # ~100 m is enough; less is kept
        except ValueError:
            pass
        radius = ascii_int(get.get("radius", ""))
        if f.point is not None and radius in RADII:
            f.radius = radius
        slug = get.get("near", "")
        if slug:
            f.near = District.objects.filter(slug=slug).first()
        elif f.point is None and request.user.is_authenticated:
            f.near = request.user.district
        return f

    def queryset(self):
        ranking = selectors.ranking_for(point=self.point, district=self.near, radius_km=self.radius)
        categories = self.categories or None
        if categories is None and self.kind:
            categories = sorted(FOOD if self.kind == "food" else ESSENTIALS)
        return selectors.feed(ranking, category=categories, fulfilment=self.fulfilment or None, query=self.query)

    @property
    def active(self) -> bool:
        return bool(self.categories or self.fulfilment or self.query or self.radius or self.kind)


@require_safe
def find_food(request: HttpRequest) -> HttpResponse:
    filters = Filters.from_request(request)
    location_allowed = True
    if request.user.is_authenticated:
        latest = privacy.latest_consent(request.user, "location")
        location_allowed = latest is None or latest.granted
        if not location_allowed:
            filters.point, filters.radius = None, None  # they withdrew consent: never use a location
    qs = filters.queryset()
    page = Paginator(qs, PER_PAGE).get_page(request.GET.get("page"))
    context = {
        "filters": filters,
        "page": page,
        "total": page.paginator.count,
        "districts": District.objects.only("slug", "name", "name_si", "name_ta"),
        "categories": Category.choices,
        "category_groups": grouped_categories(),
        "fulfilments": [(Fulfilment.PICKUP, Fulfilment.PICKUP.label), (Fulfilment.DELIVERY, Fulfilment.DELIVERY.label)],
        "radii": RADII,
        "just_shared": selectors.just_shared(),
        "location_allowed": location_allowed,
        "feed_version": feed_version(),
        # What the server actually applied (not just the address): consent can drop the location from a URL.
        "feed_key": ":".join(
            [
                str(filters.near.pk if filters.near else ""),
                filters.point.wkt if filters.point else "",
                str(filters.radius),
            ]
        ),
    }
    if filters.view == "map":
        context["map_points"] = map_points(qs[:MAP_LIMIT])
    if request.headers.get("HX-Request"):
        target = request.headers.get("HX-Target", "")
        template = "listings/_cards.html" if target.startswith("more-") else "listings/_results.html"
        return render(request, template, context)
    return render(request, "listings/find_food.html", context)


def map_points(listings) -> list[dict]:
    return [
        {
            "id": x.pk,
            "title": x.title,
            "lat": x.public_point.y,
            "lng": x.public_point.x,
            "left": f"{x.quantity_available.normalize():f} {x.unit_left}",
            "expires": x.expires_at.isoformat(),
            "url": reverse("listings:detail", args=[x.pk]),
        }
        for x in listings
        if x.public_point is not None
    ]


def _my_request(listing: Listing, user) -> FoodRequest | None:
    if not user.is_authenticated:
        return None
    return listing.requests.filter(recipient=user).order_by("-pk").first()  # type: ignore[attr-defined]


def _panel_context(request: HttpRequest, listing: Listing, error: str = "") -> dict:
    user = request.user
    mine = _my_request(listing, user)
    open_request = mine if mine and mine.status in (FoodRequest.Status.PENDING, *SHARED) else None
    return {
        "listing": listing,
        "my_request": open_request,
        "contact": contact_for(open_request, user) if open_request else None,
        "can_request": can_request_food(user) and listing.donor_id != user.pk,
        "is_donor": user.is_authenticated and listing.donor_id == user.pk,
        "idempotency_key": uuid.uuid4().hex,
        "error": error,
    }


@require_safe
def listing_detail(request: HttpRequest, pk: int) -> HttpResponse:
    listing = selectors.public_listing(pk, request.user if request.user.is_authenticated else None)
    if listing is None:
        raise Http404
    context = _panel_context(request, listing)
    context.update(
        images=list(listing.images.all()),  # type: ignore[attr-defined]
        donor_rating=summary_for(listing.donor),
        expired=listing.effective_status == Listing.Status.EXPIRED,
        live_listing=listing.pk,  # stock changes arrive over the live connection
    )
    return render(request, "listings/detail.html", context)


@require_GET
def stock(request: HttpRequest, pk: int) -> HttpResponse:
    """The live stock line, polled every minute (Phase 5 pushes it over a WebSocket instead)."""
    listing = selectors.public_listing(pk)
    if listing is None:
        raise Http404
    return render(request, "listings/_stock.html", {"listing": listing})


@login_required
@require_POST
def request_food(request: AuthedRequest, pk: int) -> HttpResponse:
    if not allow(f"request:{request.user.pk}", 30, 3600):
        return _after(request, pk, error=_("Too many requests in a short time. Please try again later."))
    try:
        create_request(
            request.user,
            pk,
            request.POST.get("quantity", ""),
            request.POST.get("message", ""),
            idempotency_key=request.POST.get("idempotency_key") or None,
        )
    except DomainError as exc:
        return _after(request, pk, error=str(exc.message))
    messages.success(request, _("Held for you. The donor has been told and will answer soon."))
    return _after(request, pk)


@login_required
@require_POST
def cancel_request(request: AuthedRequest, pk: int, request_id: int) -> HttpResponse:
    if not confirmed(request):
        return _after(request, pk, error=str(NOT_CONFIRMED))
    try:
        change_status(request.user, request_id, FoodRequest.Status.CANCELLED)
    except DomainError as exc:
        return _after(request, pk, error=str(exc.message))
    messages.success(request, _("Request cancelled. The food is back on offer."))
    return _after(request, pk)


def _after(request: HttpRequest, pk: int, error: str = "") -> HttpResponse:
    """HTMX gets the updated request panel; a normal form post goes back to the listing page."""
    if request.headers.get("HX-Request"):
        listing = selectors.public_listing(pk, request.user)
        if listing is None:
            raise Http404
        context = _panel_context(request, listing, error)
        context["inline_messages"] = True  # a swapped panel has no toast area, so it shows its own message
        return render(request, "listings/_request_panel.html", context)
    if error:
        messages.error(request, error)
    return redirect("listings:detail", pk=pk)


# ---------- Donors: post, edit and close food ----------


def _donor_only(request: HttpRequest) -> None:
    if not request.user.is_authenticated or request.user.role != "donor":
        raise PermissionDenied


@login_required
def post_food(request: AuthedRequest) -> HttpResponse:
    _donor_only(request)
    user = request.user
    initial = {"district": user.district_id, "contact_phone": user.phone}
    form = ListingForm(request.POST or None, request.FILES or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            listing = create_listing(user, form.to_input(), form.cleaned_data["photos"])
        except DomainError as exc:
            form.add_error(None, str(exc.message))
        else:
            messages.success(request, _("Your food is live. People nearby can request it now."))
            return redirect("listings:detail", pk=listing.pk)
    return render(request, "listings/post.html", {"form": form, "districts_json": json.dumps(district_centres())})


def _own_listing(request: HttpRequest, pk: int) -> Listing:
    listing = Listing.objects.select_related("district").prefetch_related("images").filter(pk=pk).first()
    if listing is None or listing.donor_id != request.user.pk:
        raise Http404
    return listing


@login_required
def edit_listing(request: AuthedRequest, pk: int) -> HttpResponse:
    _donor_only(request)
    listing = _own_listing(request, pk)
    initial = {
        "title": listing.title,
        "quantity_total": listing.quantity_total.normalize(),
        "fulfilment": listing.fulfilment,
        "expires_at": timezone.localtime(listing.expires_at).strftime(LOCAL_INPUT),
        "description": listing.description,
        "area": listing.area,
        "pickup_address": listing.pickup_address,
        "contact_phone": listing.contact_phone,
    }
    form = ListingEditForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            update_listing(request.user, pk, **form.cleaned_data)
        except DomainError as exc:
            form.add_error(None, str(exc.message))
        else:
            messages.success(request, _("Saved."))
            return redirect("listings:detail", pk=pk)
    return render(request, "listings/edit.html", {"form": form, "listing": listing, "images": listing.images.all()})  # type: ignore[attr-defined]


@login_required
@require_POST
def close(request: AuthedRequest, pk: int) -> HttpResponse:
    _donor_only(request)
    if not confirmed(request):
        messages.error(request, str(NOT_CONFIRMED))
        return redirect("listings:edit", pk=pk)
    try:
        close_listing(request.user, pk, request.POST.get("reason", ""))
        messages.success(request, _("Listing closed. Unanswered requests were declined; accepted ones go ahead."))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return redirect("dashboard:home")


@login_required
@require_POST
def add_photo(request: AuthedRequest, pk: int) -> HttpResponse:
    _donor_only(request)
    upload = request.FILES.get("photo")
    try:
        if upload is None:
            raise DomainError(_("Choose a photo first."))
        add_image(request.user, pk, upload)
        messages.success(request, _("Photo added."))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return redirect("listings:edit", pk=pk)


@login_required
@require_POST
def remove_photo(request: AuthedRequest, pk: int, image_id: int) -> HttpResponse:
    _donor_only(request)
    try:
        remove_image(request.user, image_id)
        messages.success(request, _("Photo removed."))
    except DomainError as exc:
        messages.error(request, str(exc.message))
    return redirect("listings:edit", pk=pk)


def district_centres() -> dict[int, list[float]]:
    """Where the pickup map starts for each district."""
    return {d.pk: [round(d.centroid.y, 4), round(d.centroid.x, 4)] for d in District.objects.only("pk", "centroid")}
