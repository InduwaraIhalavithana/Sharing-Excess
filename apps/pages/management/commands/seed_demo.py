"""Demo data for local development and screenshots: donors, NGOs, food across districts, events and a few completed
handovers. Only runs with DEBUG on. Every demo account uses @demo.example.test and has no usable password.

    python manage.py seed_demo           # add demo data (removes the previous demo data first)
    python manage.py seed_demo --clear   # remove demo data only
"""

import random
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.events.models import CommunityEvent, EventSignup
from apps.geo.models import District
from apps.listings.models import Listing
from apps.listings.services import snap_to_grid
from apps.organisations.models import NgoProfile
from apps.ratings.models import Rating
from apps.requests.models import FoodRequest

DOMAIN = "@demo.example.test"
FOOD = [
    (
        "Rice and curry, 5 vegetable curries",
        "cooked_meals",
        "portions",
        12,
        "Cooked for a tour group that cancelled. Packed in lunch boxes.",
    ),
    (
        "Kiribath and lunu miris from a dana",
        "cooked_meals",
        "portions",
        30,
        "Left over from the morning dana. Please bring containers.",
    ),
    ("Fresh bread loaves", "bakery", "loaves", 20, "Baked this morning, unsold at closing."),
    ("Buns and seeni sambol rolls", "bakery", "pieces", 36, "From today's batch."),
    ("Vegetable box: beans, carrots, leeks", "vegetables_fruits", "kg", 8, "Slightly misshapen, perfectly good."),
    ("Ripe bananas (ambul)", "vegetables_fruits", "kg", 6, "Ripe today; good for a day or two."),
    ("Red rice, 5 kg bags", "rice_grains", "packs", 4, "Sealed bags, best before next month."),
    ("Dhal and string hoppers", "cooked_meals", "portions", 15, "From a family function."),
    ("Curd and treacle pots", "dairy_eggs", "pieces", 10, "Kept in the fridge."),
    ("Biscuits and tea packets", "packaged", "packets", 24, "Unopened, from an office event."),
    ("King coconuts", "beverages", "pieces", 12, "Fresh from the garden."),
    (
        "Wedding buffet surplus: fried rice, chicken, dhal",
        "cooked_meals",
        "portions",
        60,
        "Served at 1 pm, kept covered.",
    ),
    ("Exercise books and pens", "school_supplies", "sets", 30, "New, for the school term. One set per child."),
    ("Children's clothes, ages 4 to 8", "clothes", "pieces", 25, "Washed and folded, good condition."),
    ("Kitchen pots and plates", "household", "sets", 4, "From a family that moved abroad."),
    ("Baby nappies, sealed packs", "baby_hygiene", "packs", 8, "Size 3, unopened."),
]
PLACES = {
    "kandy": ["Peradeniya", "Katugastota", "Kandy town"],
    "colombo": ["Colombo 05", "Maharagama", "Dehiwala"],
    "gampaha": ["Negombo", "Kadawatha"],
    "galle": ["Galle Fort", "Hikkaduwa"],
    "matale": ["Ukuwela", "Dambulla"],
    "jaffna": ["Nallur", "Chavakachcheri"],
    "nuwara-eliya": ["Welimada road", "Nanu Oya"],
    "kurunegala": ["Kurunegala town"],
    "batticaloa": ["Kallady"],
    "anuradhapura": ["New Town"],
}


class Command(BaseCommand):
    help = "Add demo data for local development (DEBUG only)."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Only remove the demo data.")

    def handle(self, *args, clear=False, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo only runs with DEBUG on (local development).")
        removed = self.clear()
        self.stdout.write(f"Removed {removed} demo accounts and their data.")
        if not clear:
            self.seed()

    def clear(self) -> int:
        demo = User.objects.filter(email__endswith=DOMAIN)
        count = demo.count()
        demo.delete()
        return count

    @transaction.atomic
    def seed(self) -> None:
        rng = random.Random(42)  # noqa: S311  repeatable demo data, not security
        now = timezone.now()
        districts = {d.slug: d for d in District.objects.all()}

        def person(email, name, role, slug):
            user = User.objects.create_user(
                email=email + DOMAIN, password=None, name=name, role=role, district=districts[slug]
            )
            user.set_unusable_password()
            user.save()
            return user

        donors = [
            person("hilltop", "Hilltop Guest House", User.Role.DONOR, "kandy"),
            person("sunrise", "Sunrise Bakery", User.Role.DONOR, "colombo"),
            person("bodhi", "Sri Bodhi dana group", User.Role.DONOR, "galle"),
            person("upcountry", "Upcountry Farm Co-op", User.Role.DONOR, "nuwara-eliya"),
            person("nallur", "Nallur Kitchen", User.Role.DONOR, "jaffna"),
        ]
        recipients = [
            person(f"family{i}", name, User.Role.RECIPIENT, slug)
            for i, (name, slug) in enumerate(
                [("Nimali Perera", "kandy"), ("Kumar Rajan", "jaffna"), ("Fathima Rizwan", "colombo")]
            )
        ]
        ngos = []
        for email, org, slug, about in [
            (
                "hillcountry",
                "Hill Country Community Kitchen",
                "kandy",
                "Cooks and shares meals with families around Kandy Lake every week.",
            ),
            (
                "coastal",
                "Coastal Food Bank",
                "galle",
                "Collects surplus food from hotels on the south coast for elders' homes.",
            ),
        ]:
            user = person(email, org, User.Role.NGO, slug)
            NgoProfile.objects.create(
                user=user, org_name=org, description=about, status=NgoProfile.Status.APPROVED, reviewed_at=now
            )
            ngos.append(user)

        listings = []
        for i in range(26):
            title, category, unit, qty, about = FOOD[i % len(FOOD)]
            slug = list(PLACES)[i % len(PLACES)]
            district = districts[slug]
            donor = donors[i % len(donors)]
            hours = rng.choice([0.7, 1.5, 2.5, 4, 6, 9, 20, 48])
            point = Point(
                district.centroid.x + rng.uniform(-0.08, 0.08),
                district.centroid.y + rng.uniform(-0.08, 0.08),
                srid=4326,
            )
            created = now - timedelta(minutes=rng.randint(3, 240))
            listing = Listing.objects.create(
                donor=donor,
                title=title,
                description=about,
                category=category,
                unit=unit,
                quantity_total=Decimal(qty),
                quantity_available=Decimal(qty),
                district=district,
                area=rng.choice(PLACES[slug]),
                pickup_point=point,
                public_point=snap_to_grid(point),
                pickup_address="Demo address, " + district.name,
                contact_phone="0770000000",
                expires_at=now + timedelta(hours=hours),
                fulfilment=rng.choice(["pickup", "pickup", "both", "delivery"]),
                safety_confirmed=True,
            )
            Listing.objects.filter(pk=listing.pk).update(created_at=created)
            listings.append(listing)

        # A few finished handovers, so the impact numbers and ratings are not empty.
        for i, listing in enumerate(listings[:6]):
            recipient = recipients[i % len(recipients)]
            held = min(listing.quantity_available, Decimal(3))
            request = FoodRequest.objects.create(
                recipient=recipient,
                listing=listing,
                quantity=held,
                status=FoodRequest.Status.COMPLETED,
                responded_at=now,
                collected_at=now,
                completed_at=now,
            )
            listing.quantity_available -= held
            listing.save(update_fields=["quantity_available"])
            Rating.objects.create(
                request=request,
                rater=recipient,
                ratee=listing.donor,
                score=rng.choice([4, 5, 5]),
                comment="Kind and on time.",
            )
            Rating.objects.create(request=request, rater=listing.donor, ratee=recipient, score=5)

        events = [
            (ngos[0], "Community kitchen at Kandy Lake", "distribution", "kandy", "Kandy Lake round", -1, 3, 40),
            (ngos[0], "Rice drive for elders' homes", "food_drive", "kandy", "Peradeniya junction", 30, 4, 25),
            (ngos[1], "Beach clean-up and lunch", "volunteering", "galle", "Unawatuna beach", 72, 5, None),
            (ngos[1], "Food safety workshop for small hotels", "workshop", "galle", "Galle library hall", 120, 2, 30),
        ]
        for owner, title, kind, slug, place, start_hours, length, capacity in events:
            start = now + timedelta(hours=start_hours)
            event = CommunityEvent.objects.create(
                owner=owner,
                title=title,
                type=kind,
                district=districts[slug],
                location=place,
                starts_at=start,
                ends_at=start + timedelta(hours=length),
                capacity=capacity,
                description="Join us to share food with people who need it. Bring a friend.",
                contact_email="events" + DOMAIN,
            )
            for r in recipients[: rng.randint(1, 3)]:
                EventSignup.objects.create(event=event, user=r)
        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data: {len(donors)} donors, {len(recipients)} recipients, {len(ngos)} NGOs, "
                f"{len(listings)} listings, {len(events)} events."
            )
        )
