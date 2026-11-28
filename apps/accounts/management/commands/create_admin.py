from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.services import ensure_admin


class Command(BaseCommand):
    help = (
        "Create the single admin account from ADMIN_EMAIL and ADMIN_PASSWORD in .env (the password is never printed)."
    )

    def handle(self, *args, **options):
        import os

        email = settings.ADMIN_EMAIL or os.environ.get("ADMIN_EMAIL", "")
        password = os.environ.get("ADMIN_PASSWORD", "")
        if not email or not password:
            raise CommandError("Set ADMIN_EMAIL and ADMIN_PASSWORD in .env, then run this again.")
        if len(password) < 12:
            raise CommandError("ADMIN_PASSWORD must be at least 12 characters.")
        user, created = ensure_admin(email, password)
        self.stdout.write(self.style.SUCCESS(f"Admin account {'created' if created else 'updated'}: {user.email}"))
