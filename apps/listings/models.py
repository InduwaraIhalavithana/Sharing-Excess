from decimal import Decimal
from typing import Any

from django.conf import settings
from django.contrib.gis.db import models
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector, SearchVectorField
from django.db.models import F, Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

MAX_DAYS_AHEAD = 30
MAX_IMAGES = 3
MAX_QUANTITY = Decimal("100000")


class Category(models.TextChoices):
    COOKED_MEALS = "cooked_meals", _("Cooked meals")
    RICE_GRAINS = "rice_grains", _("Rice and grains")
    VEGETABLES_FRUITS = "vegetables_fruits", _("Vegetables and fruit")
    BAKERY = "bakery", _("Bakery")
    DAIRY_EGGS = "dairy_eggs", _("Dairy and eggs")
    PACKAGED = "packaged", _("Packaged food")
    BEVERAGES = "beverages", _("Drinks")
    # Essentials: everyday things people go without in poverty. Same request and handover flow as food.
    CLOTHES = "clothes", _("Clothes")
    SCHOOL_SUPPLIES = "school_supplies", _("School supplies")
    HOUSEHOLD = "household", _("Household items")
    BABY_HYGIENE = "baby_hygiene", _("Baby and hygiene")
    OTHER = "other", _("Other")


ESSENTIALS = frozenset({Category.CLOTHES, Category.SCHOOL_SUPPLIES, Category.HOUSEHOLD, Category.BABY_HYGIENE})
FOOD = frozenset(Category.values) - ESSENTIALS - {Category.OTHER}


def grouped_categories() -> list[tuple[Any, list[tuple[str, Any]]]]:
    """Category choices in two groups, for <optgroup> and the find-page tabs."""
    return [
        (_("Food"), [(c.value, c.label) for c in Category if c in FOOD]),
        (_("Essentials"), [(c.value, c.label) for c in Category if c in ESSENTIALS]),
        (_("Other"), [(Category.OTHER.value, Category.OTHER.label)]),
    ]


# Shown on a card when the donor's photo is still loading or missing.
CATEGORY_EMOJI: dict[str, str] = {
    Category.COOKED_MEALS: "🍛",
    Category.RICE_GRAINS: "🍚",
    Category.VEGETABLES_FRUITS: "🥬",
    Category.BAKERY: "🍞",
    Category.DAIRY_EGGS: "🥚",
    Category.PACKAGED: "📦",
    Category.BEVERAGES: "🥤",
    Category.CLOTHES: "👕",
    Category.SCHOOL_SUPPLIES: "📚",
    Category.HOUSEHOLD: "🍳",
    Category.BABY_HYGIENE: "🍼",
    Category.OTHER: "🎁",
}


# Line icon (static/img/icons.svg) for each category, used wherever a card has no photo.
CATEGORY_ICON: dict[str, str] = {
    Category.COOKED_MEALS: "soup",
    Category.RICE_GRAINS: "wheat",
    Category.VEGETABLES_FRUITS: "apple",
    Category.BAKERY: "croissant",
    Category.DAIRY_EGGS: "milk",
    Category.PACKAGED: "package",
    Category.BEVERAGES: "cup-soda",
    Category.CLOTHES: "shirt",
    Category.SCHOOL_SUPPLIES: "backpack",
    Category.HOUSEHOLD: "sofa",
    Category.BABY_HYGIENE: "baby",
    Category.OTHER: "gift",
}


class Unit(models.TextChoices):
    KG = "kg", "kg"
    G = "g", "g"
    L = "l", "l"
    ML = "ml", "ml"
    PACKS = "packs", _("packs")
    PACKETS = "packets", _("packets")
    PORTIONS = "portions", _("portions")
    PIECES = "pieces", _("pieces")
    BOXES = "boxes", _("boxes")
    LOAVES = "loaves", _("loaves")
    MEALS = "meals", _("meals")
    SETS = "sets", _("sets")
    BAGS = "bags", _("bags")


# One of a counted unit. Weights and volumes ("1 kg") read the same either way.
UNIT_ONE = {
    Unit.PACKS: _("pack"),
    Unit.PACKETS: _("packet"),
    Unit.PORTIONS: _("portion"),
    Unit.PIECES: _("piece"),
    Unit.BOXES: _("box"),
    Unit.LOAVES: _("loaf"),
    Unit.MEALS: _("meal"),
    Unit.SETS: _("set"),
    Unit.BAGS: _("bag"),
}


def unit_label(unit: str, quantity: Decimal) -> str:
    """The unit's word for this quantity, in the reader's language: "1 pack", "2 packs"."""
    if quantity == 1 and unit in UNIT_ONE:
        return str(UNIT_ONE[Unit(unit)])
    return str(Unit(unit).label)


class Fulfilment(models.TextChoices):
    PICKUP = "pickup", _("Pickup")
    DELIVERY = "delivery", _("Delivery")
    BOTH = "both", _("Pickup or delivery")


class Listing(models.Model):
    """One post of food or essentials. `quantity_available` is what nobody holds yet; requests hold the rest."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Available")
        SOLD_OUT = "sold_out", _("All requested")
        EXPIRED = "expired", _("Expired")
        CLOSED = "closed", _("Closed")

    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("donor"), on_delete=models.CASCADE, related_name="listings"
    )
    title = models.CharField(_("food"), max_length=120)
    description = models.TextField(_("description"), blank=True, max_length=2000)
    category = models.CharField(_("category"), max_length=20, choices=Category.choices)
    unit = models.CharField(_("unit"), max_length=10, choices=Unit.choices)
    quantity_total = models.DecimalField(_("total quantity"), max_digits=10, decimal_places=2)
    quantity_available = models.DecimalField(_("quantity left"), max_digits=10, decimal_places=2)
    district = models.ForeignKey(
        "geo.District", verbose_name=_("district"), on_delete=models.PROTECT, related_name="listings"
    )
    area = models.CharField(_("town or area"), max_length=120)
    # Private: the exact pickup point, address and phone are shown only to the donor and the accepted recipient.
    pickup_point = models.PointField(_("pickup point"), srid=4326, null=True, blank=True)
    pickup_address = models.TextField(_("pickup address"), blank=True, max_length=500)
    contact_phone = models.CharField(_("contact phone"), max_length=20, blank=True)
    # Public: the pickup point snapped to a grid of about 1 km, safe to put on a map.
    public_point = models.PointField(srid=4326, null=True, blank=True)
    prepared_at = models.DateTimeField(_("prepared at"), null=True, blank=True)
    expires_at = models.DateTimeField(_("expires at"))
    fulfilment = models.CharField(_("pickup or delivery"), max_length=10, choices=Fulfilment.choices)
    safety_confirmed = models.BooleanField(_("safe and not expired"), default=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(_("posted"), auto_now_add=True)
    updated_at = models.DateTimeField(_("last changed"), auto_now=True)
    # Kept up to date by PostgreSQL itself. "simple" (no stemming) works for English, Sinhala and Tamil alike.
    search_vector = models.GeneratedField(
        expression=SearchVector("title", "description", "area", config="simple"),
        output_field=SearchVectorField(),
        db_persist=True,
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("food listing")
        verbose_name_plural = _("food listings")
        indexes = [
            models.Index(fields=["status", "expires_at"]),
            GinIndex(fields=["search_vector"]),
            # "Just shared" on Home and Find food: the newest few live listings, without reading all of them.
            models.Index(fields=["-created_at"], name="listing_active_newest", condition=Q(status="active")),
        ]
        constraints = [
            # The last line of defence: no code path can promise more food than there is.
            models.CheckConstraint(
                condition=Q(quantity_available__gte=0) & Q(quantity_available__lte=F("quantity_total")),
                name="listing_stock_in_range",
            ),
            models.CheckConstraint(condition=Q(quantity_total__gt=0), name="listing_total_positive"),
        ]

    def __str__(self) -> str:
        return self.title

    @property
    def quantity_held(self) -> Decimal:
        return self.quantity_total - self.quantity_available

    @property
    def unit_left(self) -> str:
        return unit_label(self.unit, self.quantity_available)

    @property
    def unit_held(self) -> str:
        return unit_label(self.unit, self.quantity_held)

    @property
    def effective_status(self) -> str:
        """The status as people should see it now: past its expiry time counts as expired even before the
        scheduled sweep has marked it."""
        if self.status in (self.Status.ACTIVE, self.Status.SOLD_OUT) and self.expires_at <= timezone.now():
            return self.Status.EXPIRED
        return self.status

    @property
    def emoji(self) -> str:
        return CATEGORY_EMOJI.get(self.category, "🎁")

    @property
    def icon_name(self) -> str:
        return CATEGORY_ICON.get(self.category, "gift")

    @property
    def is_essential(self) -> bool:
        return self.category in ESSENTIALS

    @property
    def shelf_minutes(self) -> int:
        """Minutes from posting to expiry: the full length of the freshness band."""
        start = self.created_at or self.expires_at
        return max(1, int((self.expires_at - start).total_seconds() // 60))


class ListingImage(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(_("photo"), upload_to="listings/%Y/%m/")
    thumbnail = models.ImageField(_("small photo"), upload_to="listings/%Y/%m/thumbs/", blank=True)
    position = models.PositiveSmallIntegerField(_("order"), default=1)

    class Meta:
        ordering = ["position"]
        verbose_name = _("listing photo")
        verbose_name_plural = _("listing photos")
        constraints = [models.UniqueConstraint(fields=["listing", "position"], name="listing_image_position")]

    def __str__(self) -> str:
        return f"{self.listing} #{self.position}"
