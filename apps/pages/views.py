import json

from django.conf import settings
from django.contrib import messages
from django.contrib.sites.requests import RequestSite
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.template.response import TemplateResponse
from django.utils.translation import gettext as _
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_GET, require_safe

from apps.core.ratelimit import allow, client_ip
from apps.events.selectors import happening_now
from apps.listings.feed_cache import feed_version
from apps.listings.models import CATEGORY_EMOJI, ESSENTIALS, FOOD, Category
from apps.listings.selectors import DistrictRanking, available_by_district, feed, just_shared
from apps.pages import help as help_content
from apps.pages import selectors
from apps.pages.models import ContactMessage
from apps.pages.sitemaps import SITEMAPS


@require_safe
def home(request: HttpRequest) -> HttpResponse:
    district = request.user.district if request.user.is_authenticated else None
    version = feed_version()
    by_district = cache.get_or_set(f"home:by-district:{version}", available_by_district, 300)
    return render(
        request,
        "pages/home.html",
        {
            "districts": selectors.districts_for_map(),
            "food_by_district": json.dumps(by_district),
            "numbers": cache.get_or_set("home:numbers:v2", selectors.home_numbers, 600),
            "food_kinds": [(c, CATEGORY_EMOJI[c], c.label) for c in Category if c in FOOD],
            "essential_kinds": [(c, CATEGORY_EMOJI[c], c.label) for c in Category if c in ESSENTIALS],
            "nearby": feed(DistrictRanking(district))[:12],  # trimmed to whole rows in the browser
            "feed_version": version,
            "just_shared": just_shared(),
            "event": selectors.featured_event(),
            "event_is_now": happening_now().exists(),
            "my_district": district,
        },
    )


@require_safe
def about(request: HttpRequest) -> HttpResponse:
    return render(request, "pages/about.html", {"numbers": selectors.home_numbers()})


@require_safe
def help_page(request: HttpRequest) -> HttpResponse:
    context = {"groups": help_content.groups(), "tour_links": help_content.tour_links(request.user)}
    return render(request, "pages/help.html", context)


@require_safe
def privacy(request: HttpRequest) -> HttpResponse:
    return render(request, "pages/privacy.html")


@require_safe
def terms(request: HttpRequest) -> HttpResponse:
    return render(request, "pages/terms.html")


@require_safe
def offline(request: HttpRequest) -> HttpResponse:
    """Shown by the service worker when there is no signal. A page of its own, so it holds nothing personal."""
    return render(request, "pages/offline.html")


def contact(request: HttpRequest) -> HttpResponse:
    errors: dict[str, str] = {}
    data = {"name": "", "email": "", "message": ""}
    if request.method == "POST":
        data = {key: request.POST.get(key, "").strip() for key in data}
        if request.POST.get("website"):  # hidden from people; bots fill it in
            return redirect("pages:contact")
        if not data["name"]:
            errors["name"] = _("Tell us your name.")
        try:
            validate_email(data["email"])
        except ValidationError:
            errors["email"] = _("Enter a valid email address.")
        # The validator allows longer addresses than the column holds.
        if len(data["email"]) > ContactMessage._meta.get_field("email").max_length:  # type: ignore[operator]
            errors["email"] = _("Enter a valid email address.")
        if len(data["message"]) < 10:
            errors["message"] = _("Write a little more so we can help.")
        if not errors and not allow(f"contact:{client_ip(request)}", 5, 3600):
            errors["message"] = _("Too many attempts. Please try again in an hour.")
        if not errors:
            ContactMessage.objects.create(name=data["name"][:120], email=data["email"], message=data["message"][:3000])
            messages.success(request, _("Thank you. Your message reached the admin, who replies by email."))
            return redirect("pages:contact")
    return render(request, "pages/contact.html", {"data": data, "errors": errors, "admin_email": settings.ADMIN_EMAIL})


@require_GET
@cache_page(60 * 60)
def sitemap(request: HttpRequest) -> HttpResponse:
    site = RequestSite(request)
    urls = []
    for sitemap_class in SITEMAPS:
        urls.extend(sitemap_class().get_urls(site=site, protocol=request.scheme))
    return TemplateResponse(request, "sitemap.xml", {"urlset": urls}, content_type="application/xml")


@require_GET
def robots(request: HttpRequest) -> HttpResponse:
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /en/admin/",
        "Disallow: /si/admin/",
        "Disallow: /ta/admin/",
        "Disallow: /*/accounts/",
        f"Sitemap: {request.scheme}://{request.get_host()}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


@require_safe
def design(request: HttpRequest) -> HttpResponse:
    """Living style guide for development checks; not part of the public site."""
    if not settings.DEBUG:
        raise Http404
    return render(request, "pages/design.html")
