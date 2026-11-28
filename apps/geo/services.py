"""Loading districts and deriving which ones border each other."""

import json
from pathlib import Path

from django.contrib.gis.geos import GEOSGeometry, MultiPolygon
from django.db import connection, transaction
from django.utils.text import slugify

from apps.geo.models import District
from apps.geo.names import SI, TA

DATA = Path(__file__).resolve().parent / "data" / "lka_adm2_simplified.geojson"

# Simplified boundaries do not always share exact edges. Within this many metres (UTM 44N, EPSG:32644) counts as
# touching. Phase 0 checked 0, 50, 250 and 1000 m: all give the same 58 pairs as the full-detail data.
TOUCH_TOLERANCE_M = 250


@transaction.atomic
def load_districts(path: Path = DATA) -> tuple[int, int]:
    """Create or update the 25 districts and recompute their neighbours. Returns (districts, neighbouring pairs)."""
    features = json.loads(path.read_text(encoding="utf-8"))["features"]
    for feature in features:
        name = feature["properties"]["shapeName"].removesuffix(" District")
        geom = GEOSGeometry(json.dumps(feature["geometry"]), srid=4326)
        if geom.geom_type == "Polygon":
            geom = MultiPolygon(geom, srid=4326)
        assert isinstance(geom, MultiPolygon)
        District.objects.update_or_create(
            name=name,
            defaults={
                "slug": slugify(name),
                "name_si": SI[name],
                "name_ta": TA[name],
                "boundary": geom,
                "centroid": geom.point_on_surface,
            },
        )
    return len(features), _derive_neighbours()


def _derive_neighbours() -> int:
    through = District.neighbours.through
    through.objects.all().delete()
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT a.id, b.id
            FROM geo_district a JOIN geo_district b ON a.id < b.id
            WHERE ST_DWithin(ST_Transform(a.boundary, 32644), ST_Transform(b.boundary, 32644), %s)
            """,
            [TOUCH_TOLERANCE_M],
        )
        pairs = cur.fetchall()
    rows = []
    for a, b in pairs:
        rows += [through(from_district_id=a, to_district_id=b), through(from_district_id=b, to_district_id=a)]
    through.objects.bulk_create(rows)
    return len(pairs)
