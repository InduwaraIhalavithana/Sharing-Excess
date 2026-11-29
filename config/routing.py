"""WebSocket routes: one live connection per page (notifications, incoming requests, stock)."""

from django.urls import path

from apps.notifications.consumers import LiveConsumer

websocket_urlpatterns = [path("ws/live/", LiveConsumer.as_asgi())]
