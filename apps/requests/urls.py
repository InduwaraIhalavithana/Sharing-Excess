from django.urls import path

from apps.requests import views

app_name = "requests"
urlpatterns = [
    path("", views.request_list, name="list"),
    path("<int:pk>/", views.request_detail, name="detail"),
    path("<int:pk>/answer/", views.answer, name="answer"),
    path("<int:pk>/step/", views.step, name="step"),
    path("<int:pk>/rate/", views.rate, name="rate"),
]
