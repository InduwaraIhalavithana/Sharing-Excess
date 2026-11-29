from django.urls import path

from apps.feedback import views

app_name = "feedback"
urlpatterns = [path("", views.feedback, name="home")]
