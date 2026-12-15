from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from apps.core.safe_input import ascii_int
from apps.listings.models import Listing
from apps.notifications.live import LANGUAGES, dashboard_group, listing_group, user_group


class LiveConsumer(AsyncWebsocketConsumer):
    """One connection per open page: the signed-in person's own group, and the listing they are looking at."""

    async def connect(self) -> None:
        self.joined: list[str] = []
        user = self.scope.get("user")
        query = parse_qs(self.scope.get("query_string", b"").decode("utf-8", "replace"))
        if user is not None and user.is_authenticated:
            self.joined.append(user_group(user.pk))
            if (query.get("page") or [""])[0] == "dashboard":
                self.joined.append(dashboard_group(user.pk))
        listing = ascii_int((query.get("listing") or [""])[0])
        lang = (query.get("lang") or ["en"])[0]
        if listing is not None and await self._may_watch(listing, user):
            self.joined.append(listing_group(listing, lang if lang in LANGUAGES else "en"))
        if not self.joined:
            await self.close()
            return
        for group in self.joined:
            await self.channel_layer.group_add(group, self.channel_name)
        await self.accept()

    @database_sync_to_async
    def _may_watch(self, listing_id: int, user) -> bool:
        """Anyone may follow the stock of a listing that exists and is not closed; a closed one only its donor and
        the admin (the same rule as its page)."""
        row = Listing.objects.filter(pk=listing_id).values("status", "donor_id").first()
        if row is None:
            return False
        if row["status"] != Listing.Status.CLOSED:
            return True
        return bool(user is not None and user.is_authenticated and (user.pk == row["donor_id"] or user.is_admin))

    async def disconnect(self, code: int) -> None:
        for group in getattr(self, "joined", []):
            await self.channel_layer.group_discard(group, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None) -> None:
        """The page never needs to send anything; ignore whatever arrives."""

    async def html(self, event: dict) -> None:
        await self.send(text_data=event["html"])
