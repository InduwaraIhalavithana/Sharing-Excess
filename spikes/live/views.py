from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from geo.models import Listing
from live.consumers import group_name


def listing(request, pk: int):
    return render(request, "live/listing.html", {"listing": get_object_or_404(Listing, pk=pk)})


@csrf_exempt  # spike only; v3 uses Django's CSRF protection for HTMX requests
@require_POST
def take(request, pk: int):
    """Take one portion under a row lock, then broadcast the new stock to every open page."""
    with transaction.atomic():
        item = Listing.objects.select_for_update().get(pk=pk)
        if item.quantity_available == 0:
            return HttpResponse("Sold out", status=409)
        item.quantity_available -= 1
        item.save(update_fields=["quantity_available"])
    html = render_to_string("live/_stock.html", {"listing": item, "oob": True})
    transaction.on_commit(
        lambda: async_to_sync(get_channel_layer().group_send)(
            group_name(pk), {"type": "stock.update", "html": html}
        )
    )
    return HttpResponse(status=204)


def fonts(request):
    return render(request, "fonts/sample.html")
