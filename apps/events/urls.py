from django.urls import path

from apps.events import views

app_name = "events"
urlpatterns = [
    path("", views.event_list, name="list"),
    path("subscribe/", views.subscribe, name="subscribe"),
    path("<int:pk>/", views.event_detail, name="detail"),
    path("<int:pk>/join/", views.join, name="join"),
    path("<int:pk>/leave/", views.leave, name="leave"),
]
