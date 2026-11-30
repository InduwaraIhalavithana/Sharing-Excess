"""Sitemaps in all three languages, with hreflang alternates for each page."""

from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.events.selectors import upcoming
from apps.listings.selectors import available
from apps.organisations.selectors import ngo_directory


class _I18nSitemap(Sitemap):
    i18n = True
    alternates = True
    x_default = True
    languages = ["en", "si", "ta"]


class StaticSitemap(_I18nSitemap):
    changefreq = "weekly"

    def items(self):
        return [
            "pages:home",
            "listings:find",
            "events:list",
            "organisations:list",
            "pages:about",
            "pages:contact",
            "pages:help",
            "pages:privacy",
            "pages:terms",
        ]

    def location(self, item):
        return reverse(item)


class ListingSitemap(_I18nSitemap):
    changefreq = "hourly"
    limit = 2000

    def items(self):
        return available().order_by("-created_at")

    def lastmod(self, item):
        return item.updated_at

    def location(self, item):
        return reverse("listings:detail", args=[item.pk])


class EventSitemap(_I18nSitemap):
    changefreq = "daily"

    def items(self):
        return upcoming()

    def lastmod(self, item):
        return item.updated_at

    def location(self, item):
        return reverse("events:detail", args=[item.pk])


class NgoSitemap(_I18nSitemap):
    changefreq = "weekly"

    def items(self):
        return ngo_directory()

    def location(self, item):
        return reverse("organisations:detail", args=[item.pk])


SITEMAPS = [StaticSitemap, ListingSitemap, EventSitemap, NgoSitemap]
