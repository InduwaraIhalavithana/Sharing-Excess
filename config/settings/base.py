"""Settings shared by every environment. Values that differ per machine come from environment variables (.env)."""

from pathlib import Path

import environ
from django.conf.locale import LANG_INFO
from django.utils.translation import gettext_lazy as _

BASE_DIR = Path(__file__).resolve().parents[2]
env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env", overwrite=False)

SECRET_KEY = env("SECRET_KEY")
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1", "web"])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=["http://localhost:8200", "http://127.0.0.1:8200"])

INSTALLED_APPS = [
    "unfold",  # must come before django.contrib.admin
    "unfold.contrib.forms",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    "django.contrib.sitemaps",
    "django.contrib.postgres",
    "django.contrib.gis",
    "django.contrib.humanize",
    "django.forms",
    "allauth",
    "allauth.account",
    "django_cotton",
    "channels",
    "apps.core",
    "apps.geo",
    "apps.accounts",
    "apps.organisations",
    "apps.listings",
    "apps.requests",
    "apps.ratings",
    "apps.reports",
    "apps.events",
    "apps.feedback",
    "apps.notifications",
    "apps.dashboard",
    "apps.privacy",
    "apps.pages",
]

MIDDLEWARE = [
    "apps.core.middleware.RequestIdMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "apps.core.middleware.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "apps.core.middleware.RememberLanguageMiddleware",
    "django.middleware.common.CommonMiddleware",
    "apps.core.middleware.NullByteMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
]

ROOT_URLCONF = "config.urls"
ASGI_APPLICATION = "config.asgi.application"
WSGI_APPLICATION = "config.wsgi.application"
SITE_ID = 1

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.ui",
                "apps.notifications.context_processors.unread",
                "apps.pages.context_processors.tour",
            ],
            "builtins": ["django.templatetags.i18n", "django.templatetags.static", "apps.core.templatetags.site"],
        },
    }
]
FORM_RENDERER = "apps.core.forms.SiteFormRenderer"

DATABASES = {"default": env.db("DATABASE_URL", engine="django.contrib.gis.db.backends.postgis")}
DATABASES["default"]["CONN_MAX_AGE"] = 0
DATABASES["default"]["OPTIONS"] = {"pool": {"min_size": 1, "max_size": 10}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REDIS_URL = env("REDIS_URL", default="redis://localhost:8202/0")
CACHES = {"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": REDIS_URL}}
SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
# redis-py 8 defaults to a 5 s socket timeout, the same as channels-redis's 5 s blocking read, so every quiet
# connection timed out. A longer timeout keeps idle live connections healthy and still catches a dead Redis.
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [{"address": REDIS_URL, "socket_timeout": 15}]},
    }
}

# ---------- Background jobs (Celery) ----------
from celery.schedules import crontab  # noqa: E402

CELERY_BROKER_URL = env("CELERY_BROKER_URL", default=REDIS_URL)
CELERY_TASK_IGNORE_RESULT = True
CELERY_TASK_ACKS_LATE = True  # a job is only removed once it has finished, so a crash does not lose it
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_TIME_LIMIT = 120
CELERY_TIMEZONE = "Asia/Colombo"
CELERY_BEAT_SCHEDULE = {
    "expire-listings": {"task": "apps.requests.tasks.expire_listings", "schedule": 300},
    "pickup-reminders": {"task": "apps.requests.tasks.pickup_reminders", "schedule": 300},
    "answer-reminders": {"task": "apps.requests.tasks.answer_reminders", "schedule": crontab(minute=10)},
    "event-reminders": {"task": "apps.events.tasks.event_reminders", "schedule": 300},
    "weekly-digest": {
        "task": "apps.notifications.tasks.weekly_digest",
        "schedule": crontab(hour=9, minute=0, day_of_week=1),
    },
    "daily-cleanup": {"task": "apps.accounts.tasks.daily_cleanup", "schedule": crontab(hour=3, minute=30)},
    "stock-self-check": {"task": "apps.listings.tasks.stock_self_check", "schedule": crontab(hour=3, minute=45)},
    "privacy-retention": {"task": "apps.privacy.tasks.apply_retention", "schedule": crontab(hour=4, minute=0)},
}

# ---------- Browser push (Web Push with VAPID keys; no Firebase) ----------
VAPID_PUBLIC_KEY = env("VAPID_PUBLIC_KEY", default="")
VAPID_PRIVATE_KEY = env("VAPID_PRIVATE_KEY", default="")
VAPID_SUBJECT = env("VAPID_SUBJECT", default="mailto:admin@sharingexcess.lk")

# ---------- Metrics and traces ----------
METRICS_TOKEN = env("METRICS_TOKEN", default="")  # /metrics answers only with "Authorization: Bearer <token>"
SITE_URL = env("SITE_URL", default="http://localhost:8200")  # for links in emails and push messages

# ---------- Accounts ----------
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "apps.accounts.hashers.PasslibPBKDF2SHA256Hasher",  # v2 accounts; upgraded to Argon2 at next sign-in
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "account_login"
LOGIN_REDIRECT_URL = "dashboard:home"
ACCOUNT_LOGOUT_REDIRECT_URL = "pages:home"  # named URL: stays in the current language

ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_SIGNUP_FORM_CLASS = "apps.accounts.forms.SignupDetailsForm"
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED = True
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_TIMEOUT = 15 * 60
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_MAX_ATTEMPTS = 5
ALLAUTH_USER_CODE_FORMAT = {"numeric": True, "length": 6, "dashed": False}  # 6-digit codes, easy to type on a phone
ACCOUNT_LOGIN_ON_EMAIL_CONFIRMATION = True
ACCOUNT_LOGOUT_ON_PASSWORD_CHANGE = False  # Django ends the user's other sessions; this one stays signed in
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_PRESERVE_USERNAME_CASING = False
ACCOUNT_EMAIL_SUBJECT_PREFIX = "Sharing Excess · "
ACCOUNT_ADAPTER = "apps.accounts.adapters.AccountAdapter"
ACCOUNT_RATE_LIMITS = {
    "login": "30/m/ip",
    "login_failed": "10/m/ip,5/5m/key",
    "signup": "20/m/ip",
    "confirm_email": "1/3m/key",
    "reset_password": "20/m/ip,5/m/key",  # NOSONAR  rate-limit names, not credentials
    "change_password": "5/m/user",  # NOSONAR
}

# ---------- Languages ----------
LANG_INFO["si"] = {"bidi": False, "code": "si", "name": "Sinhala", "name_local": "සිංහල"}  # not built into Django
LANGUAGE_CODE = "en"
LANGUAGES = [("en", _("English")), ("si", _("Sinhala")), ("ta", _("Tamil"))]
LOCALE_PATHS = [BASE_DIR / "locale"]
FORMAT_MODULE_PATH = ["config.formats"]
USE_I18N = True
TIME_ZONE = "Asia/Colombo"
USE_TZ = True

# ---------- Files ----------
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
# Files that must never be public (data exports). Not under MEDIA_ROOT, so no web server ever serves them.
PRIVATE_ROOT = Path(env("PRIVATE_ROOT", default=str(BASE_DIR / "private")))

# ---------- Email ----------
EMAIL_CONFIG = env.email_url("EMAIL_URL", default="consolemail://")
vars().update(EMAIL_CONFIG)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="Sharing Excess <no-reply@sharingexcess.lk>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL

# ---------- Security (tightened further in prod.py) ----------
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = True  # scripts read the token from the page (hx-headers), never from the cookie
DATA_UPLOAD_MAX_NUMBER_FILES = 5  # at most 3 photos per form, with room to spare
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"

# ---------- Admin (Unfold) ----------
_NAV = "apps.dashboard.admin_nav"
UNFOLD = {
    "DASHBOARD_CALLBACK": "apps.dashboard.admin_dashboard.callback",
    "SITE_TITLE": _("Sharing Excess admin"),
    "SITE_HEADER": "Sharing Excess",
    "SITE_URL": f"{_NAV}.home_url",
    "SITE_FAVICONS": [{"rel": "icon", "href": f"{_NAV}.favicon"}],
    "SHOW_HISTORY": True,
    "THEME": f"{_NAV}.theme",
    "STYLES": [f"{_NAV}.stylesheet"],
    "SCRIPTS": [f"{_NAV}.script"],
    "SIDEBAR": {"show_search": False, "show_all_applications": False, "navigation": f"{_NAV}.navigation"},
    # The site's own colours: cream and leaf green by day (dark mode swaps in gold, see static/adm/admin.css).
    "COLORS": {
        "base": {
            "50": "#f7f1e0",
            "100": "#efe7cf",
            "200": "#e2d6b4",
            "300": "#c9bb8f",
            "400": "#a39a7c",
            "500": "#6f664c",
            "600": "#524b36",
            "700": "#3b4a39",
            "800": "#2e3d30",
            "900": "#17211a",
            "950": "#0c120e",
        },
        "primary": {
            "50": "#f1f6e4",
            "100": "#dde8bf",
            "200": "#c2d98f",
            "300": "#a3c562",
            "400": "#62a115",
            "500": "#4a7d10",
            "600": "#356509",
            "700": "#2c5408",
            "800": "#244307",
            "900": "#22320c",
            "950": "#141f07",
        },
        "font": {
            "subtle-light": "#6f664c",
            "subtle-dark": "#b5ae94",
            "default-light": "#3d3723",
            "default-dark": "#dcd6c2",
            "important-light": "#26210f",
            "important-dark": "#f3eedc",
        },
    },
}

# ---------- Logging: one JSON line per event ----------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"request_id": {"()": "apps.core.logging.RequestIdFilter"}},
    "formatters": {"json": {"()": "apps.core.logging.JsonFormatter"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "json", "filters": ["request_id"]}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
    "loggers": {"django.server": {"level": "WARNING"}, "uvicorn.access": {"level": "WARNING"}},
}

# ---------- Error tracking (only when a DSN is set) ----------
SENTRY_DSN = env("SENTRY_DSN", default="")
if SENTRY_DSN:
    import sentry_sdk

    sentry_sdk.init(dsn=SENTRY_DSN, traces_sample_rate=env.float("SENTRY_TRACES", default=0.0))

# ---------- Admin account (created by `manage.py create_admin` from these; never stored in code) ----------
ADMIN_EMAIL = env("ADMIN_EMAIL", default="")
