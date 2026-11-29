from django.urls import path

from apps.listings import views

app_name = "listings"
urlpatterns = [
    path("", views.find_food, name="find"),
    path("<int:pk>/", views.listing_detail, name="detail"),
    path("<int:pk>/stock/", views.stock, name="stock"),
    path("<int:pk>/request/", views.request_food, name="request"),
    path("<int:pk>/requests/<int:request_id>/cancel/", views.cancel_request, name="cancel_request"),
]
