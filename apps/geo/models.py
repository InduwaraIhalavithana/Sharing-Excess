from django.contrib.gis.db import models
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _


class District(models.Model):
    """One of Sri Lanka's 25 districts. Boundaries: geoBoundaries gbOpen LKA ADM2 (OpenStreetMap contributors, ODbL)."""

    slug = models.SlugField(max_length=40, unique=True)
    name = models.CharField(_("name"), max_length=40, unique=True)
    name_si = models.CharField(_("name in Sinhala"), max_length=60)
    name_ta = models.CharField(_("name in Tamil"), max_length=60)
    boundary = models.MultiPolygonField(srid=4326)
    centroid = models.PointField(srid=4326)
    neighbours = models.ManyToManyField("self", symmetrical=True, blank=True, verbose_name=_("neighbouring districts"))

    class Meta:
        ordering = ["name"]
        verbose_name = _("district")
        verbose_name_plural = _("districts")

    def __str__(self) -> str:
        return self.label

    @property
    def label(self) -> str:
        """The name in the current language."""
        lang = (get_language() or "en")[:2]
        return {"si": self.name_si, "ta": self.name_ta}.get(lang) or self.name
