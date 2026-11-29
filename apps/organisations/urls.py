from django.urls import path

from apps.organisations import views

app_name = "organisations"
urlpatterns = [
    path("", views.ngo_list, name="list"),
    path("<int:pk>/", views.ngo_detail, name="detail"),
]
