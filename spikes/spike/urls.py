from django.urls import path

from geo import views as geo_views
from live import views as live_views

urlpatterns = [
    path("", geo_views.nearest, name="nearest"),
    path("listing/<int:pk>/", live_views.listing, name="listing"),
    path("listing/<int:pk>/take/", live_views.take, name="take"),
    path("fonts/", live_views.fonts, name="fonts"),
]
