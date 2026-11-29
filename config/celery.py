"""Background jobs (Celery). Each task is a small serialisable command, retried on its own (Command pattern)."""

import os

from celery import Celery
from celery.signals import setup_logging, worker_process_init

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("sharing_excess")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@setup_logging.connect
def use_django_logging(**_kwargs) -> None:
    """Workers log JSON lines like the web app does, instead of Celery's own format."""
    import logging.config

    from django.conf import settings

    logging.config.dictConfig(settings.LOGGING)


@worker_process_init.connect
def start_tracing(**_kwargs) -> None:
    from config.telemetry import setup

    setup("sharing-excess-worker")
