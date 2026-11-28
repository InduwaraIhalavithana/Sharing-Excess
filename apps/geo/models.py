from django.contrib.gis.db import models
from django.utils.translation import get_language


class District(models.Model):
    """One of Sri Lanka's 25 districts. Boundaries: geoBoundaries gbOpen LKA ADM2 (OpenStreetMap contributors, ODbL)."""

    slug = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=40, unique=True)
    name_si = models.CharField(max_length=60)
    name_ta = models.CharField(max_length=60)
    boundary = models.MultiPolygonField(srid=4326)
    centroid = models.PointField(srid=4326)
    neighbours = models.ManyToManyField("self", symmetrical=True, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.label

    @property
    def label(self) -> str:
        """The name in the current language."""
        lang = (get_language() or "en")[:2]
        return {"si": self.name_si, "ta": self.name_ta}.get(lang) or self.name
