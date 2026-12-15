"""Find uploaded photos that no database row uses any more, and optionally delete them.

    manage.py clean_orphan_files            list them (nothing is deleted)
    manage.py clean_orphan_files --delete   delete them

Files modified in the last hour are skipped, so a photo that is being uploaded right now is never taken."""

import time
from pathlib import Path
from typing import Any

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db.models import FileField

RECENT_SECONDS = 3600


def used_names() -> set[str]:
    names: set[str] = set()
    for model in apps.get_models():
        for field in model._meta.get_fields():
            if isinstance(field, FileField):
                names.update(
                    n.replace("\\", "/")
                    for n in model._default_manager.exclude(**{field.name: ""}).values_list(field.name, flat=True)
                )
    return names


def find_orphans(root: Path, now: float | None = None) -> list[Path]:
    now = time.time() if now is None else now
    used = used_names()
    found = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name.startswith(".") or now - path.stat().st_mtime < RECENT_SECONDS:
            continue
        if path.relative_to(root).as_posix() not in used:
            found.append(path)
    return found


class Command(BaseCommand):
    help = "List (or with --delete, remove) uploaded files that no record uses."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument("--delete", action="store_true", help="remove the files instead of only listing them")

    def handle(self, *args: Any, **options: Any) -> None:
        root = Path(settings.MEDIA_ROOT)
        orphans = find_orphans(root) if root.exists() else []
        size = 0
        for path in orphans:
            size += path.stat().st_size
            self.stdout.write(path.relative_to(root).as_posix())
            if options["delete"]:
                path.unlink()
        verb = "Deleted" if options["delete"] else "Found"
        self.stdout.write(self.style.SUCCESS(f"{verb} {len(orphans)} unused file(s), {size / 1024:.0f} KB."))
