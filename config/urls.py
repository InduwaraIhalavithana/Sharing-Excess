from allauth.account.decorators import secure_admin_login
from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import URLPattern, URLResolver, include, path
from django.utils.translation import gettext_lazy as _
from django.views.generic import RedirectView

from apps.accounts import views as account_views
from apps.core import views as core_views
from apps.notifications import views as notification_views
from apps.pages import views as page_views
from apps.reports import views as report_views

admin.site.site_header = "Sharing Excess"
admin.site.site_title = _("Sharing Excess admin")
admin.site.index_title = _("Home")
# The admin signs in through allauth like everyone else, so its rate limits and email checks apply there too.
admin.site.login = secure_admin_login(admin.site.login)  # type: ignore[method-assign]

urlpatterns: list[URLPattern | URLResolver] = [
    path("health/", core_views.health, name="health"),
    path("metrics", core_views.metrics, name="metrics"),
    path(".well-known/security.txt", core_views.security_txt, name="security_txt"),
    path("set-theme/", core_views.set_theme, name="set_theme"),
    path("low-data/", core_views.set_low_data, name="set_low_data"),
    path("manifest.webmanifest", core_views.manifest, name="manifest"),
    path("sitemap.xml", page_views.sitemap, name="sitemap"),
    path("robots.txt", page_views.robots, name="robots"),
    path("sw.js", notification_views.service_worker, name="service_worker"),
    path("favicon.ico", RedirectView.as_view(url=settings.STATIC_URL + "img/favicon-se.ico", permanent=True)),
]

urlpatterns += i18n_patterns(
    path("admin/", admin.site.urls),
    path("accounts/", include("allauth.urls")),
    path("food/", include("apps.listings.urls")),
    path("events/", include("apps.events.urls")),
    path("ngos/", include("apps.organisations.urls")),
    path("people/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("requests/", include("apps.requests.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("feedback/", include("apps.feedback.urls")),
    path("report/", report_views.report, name="report"),
    path("settings/", account_views.settings_page, name="settings"),
    path("settings/privacy/", include("apps.privacy.urls")),
    path("", include("apps.pages.urls")),
    prefix_default_language=True,
)

handler404 = "apps.core.views.not_found"
handler500 = "apps.core.views.server_error"

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
