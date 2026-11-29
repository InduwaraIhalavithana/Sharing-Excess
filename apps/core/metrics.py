"""Prometheus metrics: requests per route and how long they take, background jobs done and failed.
Business numbers (food on offer, open requests) are added by apps.dashboard.metrics at scrape time."""

from celery.signals import task_failure, task_retry, task_success
from prometheus_client import Counter, Histogram

REQUESTS = Counter("se_http_requests_total", "HTTP requests", ["method", "route", "status"])
LATENCY = Histogram(
    "se_http_request_seconds",
    "Time to answer an HTTP request",
    ["route"],
    buckets=(0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)
TASKS = Counter("se_jobs_total", "Background jobs", ["task", "outcome"])


def observe_request(method: str, route: str, status: int, seconds: float) -> None:
    REQUESTS.labels(method, route, str(status)).inc()
    LATENCY.labels(route).observe(seconds)


@task_success.connect
def _done(sender=None, **_kwargs) -> None:
    TASKS.labels(getattr(sender, "name", "?"), "success").inc()


@task_failure.connect
def _failed(sender=None, **_kwargs) -> None:
    TASKS.labels(getattr(sender, "name", "?"), "failure").inc()


@task_retry.connect
def _retried(sender=None, **_kwargs) -> None:
    TASKS.labels(getattr(sender, "name", "?"), "retry").inc()
