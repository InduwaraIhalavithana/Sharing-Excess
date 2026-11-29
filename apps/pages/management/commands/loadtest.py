"""Data for the k6 load test (loadtests/k6/load.js). Only runs with DEBUG on, and every account it makes uses
@e2e.example.test with no usable password. Run it on the throwaway load-test stack, never on real data.

    python manage.py loadtest --setup /out/loadtest.json   # a donor with 10 portions and 50 signed-in recipients
    python manage.py loadtest --check /out/loadtest.json   # after the run: was anything oversold?
    python manage.py loadtest --clear                      # remove it all
"""

import json
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY
from django.contrib.sessions.backends.cached_db import SessionStore
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.models import User
from apps.geo.models import District
from apps.listings.models import Fulfilment, Listing
from apps.requests.models import FoodRequest

PREFIX = "load-"
DOMAIN = "@e2e.example.test"
RECIPIENTS = 50
PORTIONS = 10


class Command(BaseCommand):
    help = "Set up, check or clear the data for the k6 load test (DEBUG only)."

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--setup", metavar="FILE")
        group.add_argument("--check", metavar="FILE")
        group.add_argument("--clear", action="store_true")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("The load-test data is for development stacks only (DEBUG must be on).")
        if options["clear"]:
            self.clear_data()
        elif options["setup"]:
            self.setup_data(options["setup"])
        else:
            self.check_stock(options["check"])

    def clear_data(self) -> None:
        users = User.objects.filter(email__startswith=PREFIX, email__endswith=DOMAIN)
        FoodRequest.objects.filter(recipient__in=users).delete()
        Listing.objects.filter(donor__in=users).delete()
        count, _ = users.delete()
        self.stdout.write(f"removed {count} load-test rows")

    def setup_data(self, path: str) -> None:
        self.clear_data()
        kandy = District.objects.get(slug="kandy")
        donor = User.objects.create_user(
            email=f"{PREFIX}donor{DOMAIN}", password=None, name="Load Donor", role=User.Role.DONOR, district=kandy
        )
        listing = Listing.objects.create(
            donor=donor,
            title="Load test: rice packets",
            category="cooked_meals",
            unit="portions",
            quantity_total=Decimal(PORTIONS),
            quantity_available=Decimal(PORTIONS),
            district=kandy,
            area="Peradeniya",
            pickup_address="Load test",
            contact_phone="0770000000",
            expires_at=timezone.now() + timedelta(hours=6),
            pickup_point=kandy.centroid,
            fulfilment=Fulfilment.PICKUP,
        )
        sessions = []
        for i in range(RECIPIENTS):
            user = User.objects.create_user(
                email=f"{PREFIX}{i:02d}{DOMAIN}",
                password=None,
                name=f"Load {i:02d}",
                role=User.Role.RECIPIENT,
                district=kandy,
            )
            store = SessionStore()
            store[SESSION_KEY] = str(user.pk)
            store[BACKEND_SESSION_KEY] = "django.contrib.auth.backends.ModelBackend"
            store[HASH_SESSION_KEY] = user.get_session_auth_hash()
            store.create()
            sessions.append(store.session_key)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"listing": listing.pk, "portions": PORTIONS, "sessions": sessions}, fh)
        self.stdout.write(f"listing {listing.pk} with {PORTIONS} portions; {RECIPIENTS} recipients signed in")

    def check_stock(self, path: str) -> None:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        listing = Listing.objects.get(pk=data["listing"])
        active = FoodRequest.objects.filter(listing=listing).exclude(status=FoodRequest.Status.CANCELLED)
        held = active.aggregate(total=Sum("quantity"))["total"] or Decimal(0)
        report = {
            "requests_accepted": active.count(),
            "portions_held": str(held),
            "portions_left": str(listing.quantity_available),
            "portions_total": str(listing.quantity_total),
        }
        self.stdout.write(json.dumps(report))
        if held + listing.quantity_available != listing.quantity_total or listing.quantity_available < 0:
            raise CommandError(f"stock does not add up: {report}")
        if held > listing.quantity_total:
            raise CommandError(f"oversold: {report}")
        self.stdout.write("stock adds up: nothing oversold")
