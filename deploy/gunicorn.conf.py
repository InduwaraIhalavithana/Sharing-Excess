"""gunicorn for ordinary pages (WSGI). WebSockets (/ws/) go to the separate ASGI service; see deploy/nginx/nginx.conf.

Processes x threads = how many requests run at once. Rendering pages is CPU work in Python, so processes matter more
than threads (measured 2026-11-29: 16 processes x 1 thread served 4x more than 8 x 8). WEB_CONCURRENCY (processes)
and WEB_THREADS can be tuned per server without a rebuild.
"""

import multiprocessing
import os

bind = "0.0.0.0:8004"
worker_class = "gthread"
workers = int(os.environ.get("WEB_CONCURRENCY", min(2 * multiprocessing.cpu_count() + 1, 12)))
threads = int(os.environ.get("WEB_THREADS", 2))
timeout = 30
graceful_timeout = 10
keepalive = 5
max_requests = 2000  # recycle workers now and then, so a slow leak never grows
max_requests_jitter = 200
forwarded_allow_ips = "*"  # nginx is the only way in; Django reads X-Forwarded-Proto itself
accesslog = None  # the app logs one JSON line per request (apps.core.middleware.RequestIdMiddleware)
errorlog = "-"
