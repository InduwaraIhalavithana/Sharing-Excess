"""Domain events inside the monolith (Observer pattern).

Services call `emit("request_accepted", request_id=...)`; handlers subscribe with `@subscribe("request_accepted")`.
Handlers run only after the transaction commits, so a rolled-back change never notifies anyone, and a failing
handler is logged without undoing the change that already happened. In Phase 5 handlers hand work to Celery.
"""

import logging
from collections import defaultdict
from collections.abc import Callable
from typing import Any

from django.db import transaction

log = logging.getLogger("sharing_excess.events")

Handler = Callable[..., None]
_handlers: dict[str, list[Handler]] = defaultdict(list)


def subscribe(name: str) -> Callable[[Handler], Handler]:
    def register(handler: Handler) -> Handler:
        if handler not in _handlers[name]:
            _handlers[name].append(handler)
        return handler

    return register


def emit(name: str, **payload: Any) -> None:
    transaction.on_commit(lambda: dispatch(name, payload))


def dispatch(name: str, payload: dict[str, Any]) -> None:
    for handler in list(_handlers.get(name, ())):
        try:
            handler(**payload)
        except Exception:
            log.exception("event handler failed", extra={"event": name, "handler": handler.__qualname__})


def handlers_for(name: str) -> list[Handler]:
    return list(_handlers.get(name, ()))
