import os

os.environ.setdefault("SECRET_KEY", "test-only-not-a-secret-0123456789abcdefghijklmnop")
# Local test database only (same default as compose.yaml); CI and Docker set DATABASE_URL themselves.
os.environ.setdefault("DATABASE_URL", "postgis://sharing:sharing-local@localhost:8201/sharing_excess")  # NOSONAR

from .base import *  # noqa: F403

DEBUG = False
# Fixed values, so that a developer's .env cannot change what the tests see.
SITE_URL = "http://localhost:8200"
ADMIN_EMAIL = ""
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher", *PASSWORD_HASHERS]  # noqa: F405  fast tests
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
SESSION_ENGINE = "django.contrib.sessions.backends.db"
CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
ACCOUNT_RATE_LIMITS = False  # type: ignore[assignment]  # allauth accepts False to turn limits off

# Background jobs run inline in tests, so a test sees their effects at once.
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
VAPID_PUBLIC_KEY = ""
VAPID_PRIVATE_KEY = ""
