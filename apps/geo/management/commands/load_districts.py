from django.core.management.base import BaseCommand

from apps.geo.services import load_districts


class Command(BaseCommand):
    help = "Load Sri Lanka's 25 district boundaries and compute neighbouring districts (safe to re-run)."

    def handle(self, *args, **options):
        districts, pairs = load_districts()
        self.stdout.write(self.style.SUCCESS(f"{districts} districts, {pairs} neighbouring pairs"))
