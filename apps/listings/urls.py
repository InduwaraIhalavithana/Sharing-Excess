from django.urls import path

from apps.listings import views

app_name = "listings"
urlpatterns = [
    path("", views.find_food, name="find"),
    path("new/", views.post_food, name="post"),
    path("<int:pk>/", views.listing_detail, name="detail"),
    path("<int:pk>/edit/", views.edit_listing, name="edit"),
    path("<int:pk>/close/", views.close, name="close"),
    path("<int:pk>/photos/", views.add_photo, name="add_photo"),
    path("<int:pk>/photos/<int:image_id>/remove/", views.remove_photo, name="remove_photo"),
    path("<int:pk>/stock/", views.stock, name="stock"),
    path("<int:pk>/request/", views.request_food, name="request"),
    path("<int:pk>/requests/<int:request_id>/cancel/", views.cancel_request, name="cancel_request"),
]
