"""Keep uploaded files in step with their database rows.

A photo row can disappear without our own service code running: the admin's inline delete, a cascade from a deleted
listing or event, a bulk delete. This hook removes the files then, but only once the transaction has committed, so a
rolled-back delete never costs anyone their photo."""

from typing import Any

from django.core.files.storage import Storage
from django.db import transaction
from django.db.models import Model, signals
from django.db.models.fields.files import FieldFile


def _delete_all(doomed: list[tuple[Storage, str]]) -> None:
    for storage, name in doomed:
        storage.delete(name)


def remove_files_with_row(model: type[Model], *field_names: str) -> None:
    def drop(sender: type[Model], instance: Model, **_: Any) -> None:
        files: list[FieldFile] = [getattr(instance, name) for name in field_names]
        doomed = [(f.storage, f.name) for f in files if f and f.name]
        if doomed:
            transaction.on_commit(lambda: _delete_all(doomed))

    signals.post_delete.connect(drop, sender=model, weak=False, dispatch_uid=f"files-{model._meta.label_lower}")
