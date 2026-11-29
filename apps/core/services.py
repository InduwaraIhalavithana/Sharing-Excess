from collections.abc import Callable
from typing import Any

from django.db import IntegrityError, models, transaction

from apps.core.models import AuditLog, IdempotencyKey


def run_once[M: models.Model](
    user: Any, key: str | None, scope: str, model: type[M], create: Callable[[], M]
) -> tuple[M, bool]:
    """Run `create` once per (user, key, scope). A second call with the same key returns the first result.

    The key row is inserted first, so a parallel second call waits on the unique index and then finds the
    finished first result; if the first call fails, its key row rolls back with it and a retry can succeed.
    """
    if not key:
        return create(), True
    key = key[:64]
    with transaction.atomic():
        try:
            with transaction.atomic():
                record = IdempotencyKey.objects.create(user=user, key=key, scope=scope)
        except IntegrityError:
            record = IdempotencyKey.objects.get(user=user, key=key, scope=scope)
            return model._default_manager.get(pk=record.result_id), False
        obj = create()
        record.result_id = str(obj.pk)
        record.save(update_fields=["result_id"])
        return obj, True


def audit(actor: Any, action: str, target: models.Model, **detail: Any) -> AuditLog:
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "pk", None) else None,
        action=action,
        target_type=target._meta.label_lower,
        target_id=str(target.pk),
        target_repr=str(target)[:200],
        detail={k: _plain(v) for k, v in detail.items()},
    )


def _plain(value: Any) -> Any:
    return value if isinstance(value, str | int | float | bool | type(None) | list | dict) else str(value)
