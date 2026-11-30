"""Signed-in sessions for the demo accounts, for screenshots (tests/e2e/test_screenshots.py). DEBUG only, and only for
@demo.example.test accounts made by seed_demo, which have no usable password.

    python manage.py demo_sessions .screenshot-sessions.json   # {"donor": key, "recipient": key, "ngo": key}

It also gives the demo donor two requests waiting for an answer, so the dashboard shows what a donor's day looks like.
"""

import contextlib
import json

from django.conf import settings
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY
from django.contrib.sessions.backends.cached_db import SessionStore
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User
from apps.core.errors import DomainError
from apps.listings.models import Listing
from apps.requests.models import FoodRequest
from apps.requests.services import create_request

DOMAIN = "@demo.example.test"
WHO = {"donor": "hilltop", "recipient": "family0", "ngo": "hillcountry"}


class Command(BaseCommand):
    help = "Write signed-in sessions for the demo accounts (DEBUG only)."

    def add_arguments(self, parser):
        parser.add_argument("path")

    def handle(self, *args, path, **options):
        if not settings.DEBUG:
            raise CommandError("demo_sessions only runs with DEBUG on (local development).")
        users = {role: User.objects.filter(email=f"{name}{DOMAIN}").first() for role, name in WHO.items()}
        if not all(users.values()):
            raise CommandError("Run seed_demo first.")
        listing = Listing.objects.filter(donor=users["donor"], status=Listing.Status.ACTIVE).first()
        if listing and not FoodRequest.objects.filter(listing=listing, status=FoodRequest.Status.PENDING).exists():
            for name, message in (("family1", "For my two children, thank you!"), ("family2", "I can come at 5 pm.")):
                person = User.objects.get(email=f"{name}{DOMAIN}")
                with contextlib.suppress(DomainError):  # sold out or not allowed: the dashboard shows fewer requests
                    create_request(person, listing.pk, 1, message)
        sessions = {}
        for role, user in users.items():
            assert user is not None
            store = SessionStore()
            store[SESSION_KEY] = str(user.pk)
            store[BACKEND_SESSION_KEY] = "django.contrib.auth.backends.ModelBackend"
            store[HASH_SESSION_KEY] = user.get_session_auth_hash()
            store.create()
            sessions[role] = store.session_key
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(sessions, fh)
        self.stdout.write(f"Sessions for {', '.join(sessions)} written to {path}")
