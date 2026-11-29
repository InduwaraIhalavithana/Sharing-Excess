"""WSGI entry point: production serves ordinary pages through gunicorn (several processes and threads) and only the
WebSocket traffic (/ws/) through the ASGI server, because Django runs one ordinary view at a time per ASGI process."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

from config.telemetry import setup as setup_tracing

setup_tracing("sharing-excess-web")
application = get_wsgi_application()
