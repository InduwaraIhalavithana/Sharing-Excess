"""Load the 25 district boundaries from geoBoundaries and derive neighbours with PostGIS.

Data: geoBoundaries gbOpen LKA ADM2 (simplified), from OpenStreetMap, ODbL 1.0.
"""
import json
from pathlib import Path

from django.contrib.gis.geos import GEOSGeometry, MultiPolygon
from django.core.management.base import BaseCommand
from django.db import connection, transaction

from geo.models import District

DATA = Path(__file__).resolve().parents[2] / "data" / "lka_adm2_simplified.geojson"

# Simplified polygons do not always share exact edges, so "touching" means within this many metres,
# measured in UTM zone 44N (EPSG:32644), which covers Sri Lanka.
TOLERANCE_M = 250


class Command(BaseCommand):
    help = "Load district boundaries and compute neighbouring districts."

    def add_arguments(self, parser):
        parser.add_argument("--tolerance", type=float, default=TOLERANCE_M)

    @transaction.atomic
    def handle(self, *args, tolerance: float, **options):
        features = json.loads(DATA.read_text(encoding="utf-8"))["features"]
        District.objects.all().delete()
        for feature in features:
            name = feature["properties"]["shapeName"].removesuffix(" District")
            geom = GEOSGeometry(json.dumps(feature["geometry"]), srid=4326)
            if geom.geom_type == "Polygon":
                geom = MultiPolygon(geom, srid=4326)
            District.objects.create(
                name=name,
                iso_code=feature["properties"].get("shapeISO") or "",
                boundary=geom,
                centroid=geom.point_on_surface,
            )

        with connection.cursor() as cur:
            cur.execute(
                """
                SELECT a.id, b.id
                FROM geo_district a JOIN geo_district b ON a.id < b.id
                WHERE ST_DWithin(ST_Transform(a.boundary, 32644), ST_Transform(b.boundary, 32644), %s)
                """,
                [tolerance],
            )
            rows = cur.fetchall()
        by_id = {d.id: d for d in District.objects.all()}
        for a, b in rows:
            by_id[a].neighbours.add(by_id[b])
        self.stdout.write(f"{len(features)} districts, {len(rows)} neighbouring pairs (tolerance {tolerance} m)")
