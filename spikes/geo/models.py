from django.contrib.gis.db import models
from django.db.models import CheckConstraint, F, Q


class District(models.Model):
    name = models.CharField(max_length=40, unique=True)
    iso_code = models.CharField(max_length=10, blank=True)
    boundary = models.MultiPolygonField(srid=4326)
    centroid = models.PointField(srid=4326)
    neighbours = models.ManyToManyField("self", symmetrical=True, blank=True)

    def __str__(self) -> str:
        return self.name


class Listing(models.Model):
    title = models.CharField(max_length=120)
    district = models.ForeignKey(District, on_delete=models.PROTECT)
    # Geography column: distances come back in metres without manual projection.
    public_point = models.PointField(geography=True, srid=4326)
    quantity_total = models.PositiveIntegerField()
    quantity_available = models.PositiveIntegerField()

    class Meta:
        constraints = [
            CheckConstraint(
                condition=Q(quantity_available__gte=0) & Q(quantity_available__lte=F("quantity_total")),
                name="listing_stock_within_total",
            )
        ]

    def __str__(self) -> str:
        return self.title
