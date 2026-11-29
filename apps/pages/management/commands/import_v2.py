"""Move v2's accounts and records into v3. A dry run unless --commit is given. See docs/import-v2.md.

    python manage.py import_v2 --source postgresql://user:pass@db:5432/v2_copy --uploads /v2-uploads
    python manage.py import_v2 --source ... --uploads ... --commit

Refuses to write with DEBUG off unless --production is also given.
"""

import os
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.pages.v2_import import TABLES, Importer, PostgresSource


class DryRun(Exception):
    pass


class Command(BaseCommand):
    help = "Import v2 data (dry run unless --commit)."

    def add_arguments(self, parser):
        parser.add_argument("--source", default=os.environ.get("V2_DATABASE_URL", ""), help="v2 database URL")
        parser.add_argument("--uploads", default="", help="v2's uploads folder, for photos")
        parser.add_argument("--commit", action="store_true", help="Write the data (without it nothing is saved).")
        parser.add_argument("--production", action="store_true", help="Allow writing with DEBUG off.")

    def handle(self, *args, source, uploads, commit, production, **options):
        if not source:
            raise CommandError("Give the v2 database with --source or V2_DATABASE_URL.")
        if commit and not settings.DEBUG and not production:
            raise CommandError("DEBUG is off: this looks like production. Add --production if you mean it.")
        folder = Path(uploads) if uploads else None
        if folder is not None and not folder.is_dir():
            raise CommandError(f"Uploads folder not found: {folder}")
        src = PostgresSource(source)
        try:
            with transaction.atomic():
                result = Importer(src, folder, dry_run=not commit).run()
                if not commit:
                    raise DryRun
        except DryRun:
            pass
        finally:
            src.close()
        self.stdout.write("Dry run: nothing was saved.\n" if not commit else "Saved.\n")
        for table in TABLES:
            self.stdout.write(f"  {table:<18} added {result.added[table]:>4}   skipped {result.skipped[table]:>4}")
        self.stdout.write(f"  {'photo copies':<18} {result.added['photos']:>10}")
        for note in result.notes:
            self.stdout.write(f"  - {note}")
        if not commit:
            self.stdout.write(self.style.WARNING("Run again with --commit to save."))
