from django.urls import path

from apps.accounts import views

app_name = "people"
urlpatterns = [path("<int:pk>/", views.profile, name="profile")]
