import pytest
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from django.core.management import call_command
from django.test import Client

from geo.models import Listing
from spike.asgi import application


@pytest.mark.asyncio
@pytest.mark.django_db(transaction=True)
async def test_taking_a_portion_pushes_new_stock_to_open_pages():
    await sync_to_async(call_command)("load_districts")
    await sync_to_async(call_command)("seed_spike")
    listing = await Listing.objects.afirst()

    viewer = WebsocketCommunicator(application, f"/ws/listing/{listing.pk}/")
    connected, _ = await viewer.connect()
    assert connected

    response = await sync_to_async(Client().post)(f"/listing/{listing.pk}/take/")
    assert response.status_code == 204

    html = await viewer.receive_from(timeout=5)
    assert 'hx-swap-oob="true"' in html
    assert f">{listing.quantity_total - 1}<" in html
    await viewer.disconnect()


@pytest.mark.django_db
def test_pages_send_a_strict_csp(client):
    call_command("load_districts")
    response = client.get("/fonts/")
    csp = response.headers["Content-Security-Policy"]
    assert "script-src 'self'" in csp and "unsafe" not in csp
