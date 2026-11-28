from django.urls import path

from live.consumers import ListingConsumer

websocket_urlpatterns = [
    path("ws/listing/<int:pk>/", ListingConsumer.as_asgi()),
]
