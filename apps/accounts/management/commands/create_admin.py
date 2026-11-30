from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User
from apps.accounts.services import ensure_admin


class Command(BaseCommand):
    help = (
        "Create the single admin account from ADMIN_EMAIL and ADMIN_PASSWORD in .env (the password is never printed). "
        "With --exists, only report whether an admin account is already there (exit code 0 if it is)."
    )

    def add_arguments(self, parser):
        parser.add_argument("--exists", action="store_true", help="Only check whether an admin account exists.")

    def handle(self, *args, exists=False, **options):
        import os

        current = User.objects.filter(role=User.Role.ADMIN).order_by("pk").first()
        if exists:
            if current is None:
                raise CommandError("There is no admin account yet.")
            self.stdout.write(f"Admin account already set up: {current.email}")
            return
        email = (settings.ADMIN_EMAIL or os.environ.get("ADMIN_EMAIL", "")).strip().lower()
        password = os.environ.get("ADMIN_PASSWORD", "")
        if not email or not password:
            raise CommandError("Set ADMIN_EMAIL and ADMIN_PASSWORD in .env, then run this again.")
        if len(password) < 12:
            raise CommandError("ADMIN_PASSWORD must be at least 12 characters.")
        if current is not None and current.email != email:
            raise CommandError(f"The site already has its one admin account ({current.email}); no second one.")
        user, created = ensure_admin(email, password)
        self.stdout.write(self.style.SUCCESS(f"Admin account {'created' if created else 'updated'}: {user.email}"))
