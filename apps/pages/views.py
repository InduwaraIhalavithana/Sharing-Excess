from django.conf import settings
from django.http import Http404
from django.shortcuts import render

from apps.pages import selectors


def home(request):
    return render(request, "pages/home.html", {"districts": selectors.districts_for_map()})


def design(request):
    """Living style guide for development checks; not part of the public site."""
    if not settings.DEBUG:
        raise Http404
    return render(request, "pages/design.html")
