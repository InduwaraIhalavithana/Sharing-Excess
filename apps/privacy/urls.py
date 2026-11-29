from django.urls import path

from apps.privacy import views

app_name = "privacy"
urlpatterns = [
    path("", views.privacy_page, name="home"),
    path("consent/", views.consent, name="consent"),
    path("export/", views.request_export, name="export"),
    path("export/<str:token>/", views.download_export, name="download"),
    path("delete/", views.delete_account, name="delete"),
]
