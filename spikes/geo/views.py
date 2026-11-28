from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point
from django.shortcuts import render

from geo.models import Listing

KANDY = (80.6337, 7.2906)  # lng, lat


def nearest(request):
    """Listings ordered by real distance from a point (default: Kandy town)."""
    try:
        lng = float(request.GET.get("lng", KANDY[0]))
        lat = float(request.GET.get("lat", KANDY[1]))
    except ValueError:
        lng, lat = KANDY
    here = Point(lng, lat, srid=4326)
    listings = (
        Listing.objects.select_related("district")
        .annotate(distance=Distance("public_point", here))
        .order_by("distance")[:30]
    )
    return render(request, "nearest.html", {"listings": listings, "lat": lat, "lng": lng})
