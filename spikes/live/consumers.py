from channels.generic.websocket import AsyncWebsocketConsumer


def group_name(listing_id: int) -> str:
    return f"listing.{listing_id}"


class ListingConsumer(AsyncWebsocketConsumer):
    """Pushes rendered HTML fragments for one listing; HTMX's ws extension swaps them in (hx-swap-oob)."""

    async def connect(self):
        self.group = group_name(int(self.scope["url_route"]["kwargs"]["pk"]))
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        await self.channel_layer.group_discard(self.group, self.channel_name)

    async def stock_update(self, event):
        await self.send(text_data=event["html"])
