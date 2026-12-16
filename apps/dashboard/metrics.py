"""Business numbers for Prometheus, read from the database at each scrape (cheap counts)."""

from prometheus_client.core import GaugeMetricFamily
from prometheus_client.registry import REGISTRY, Collector


class BusinessCollector(Collector):
    def describe(self):
        """Names only: registering must not touch the database (it happens while the app starts)."""
        yield GaugeMetricFamily("se_listings_available", "Food listings on offer now")
        yield GaugeMetricFamily("se_requests_open", "Requests in progress", labels=["status"])
        yield GaugeMetricFamily("se_push_subscriptions", "Browsers subscribed to push")

    def collect(self):
        from apps.listings.selectors import available
        from apps.notifications.models import PushSubscription
        from apps.requests.machine import OPEN
        from apps.requests.models import FoodRequest

        yield GaugeMetricFamily("se_listings_available", "Food listings on offer now", value=available().count())
        requests = GaugeMetricFamily("se_requests_open", "Requests in progress", labels=["status"])
        for status in OPEN:
            requests.add_metric([status], FoodRequest.objects.filter(status=status).count())
        yield requests
        yield GaugeMetricFamily(
            "se_push_subscriptions", "Browsers subscribed to push", value=PushSubscription.objects.count()
        )


_registered = False


def register() -> None:
    global _registered
    if not _registered:
        REGISTRY.register(BusinessCollector())
        _registered = True
