"""A handful of fake listings at known places, for checking distance ordering and live stock by hand."""
from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand

from geo.models import District, Listing

PLACES = [
    ("Rice and curry, 12 portions", "Kandy", 80.6337, 7.2906, 12),
    ("Bread loaves", "Matale", 80.6234, 7.4675, 20),
    ("Vegetable box", "Colombo", 79.8612, 6.9271, 8),
    ("Kiribath for a dana", "Galle", 80.2170, 6.0535, 30),
    ("Thosai and sambar", "Jaffna", 80.0255, 9.6615, 15),
]


class Command(BaseCommand):
    def handle(self, *args, **options):
        Listing.objects.all().delete()
        for title, district, lng, lat, qty in PLACES:
            Listing.objects.create(
                title=title,
                district=District.objects.get(name=district),
                public_point=Point(lng, lat, srid=4326),
                quantity_total=qty,
                quantity_available=qty,
            )
        self.stdout.write(f"{len(PLACES)} listings")
