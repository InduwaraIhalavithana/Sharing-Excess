"""The food request lifecycle as an explicit state machine (State pattern, as a transition table).

    pending ──accept──> accepted ──collect──> collected ──complete──> completed
       │                   │  └──────────────complete─────────────────────┘
       ├─decline/expire    ├─cancel / no-show
       └─cancel            ▼
                    declined · cancelled · no_show · expired   (final; their quantity goes back to the listing)

Only the moves in TRANSITIONS exist; everything else raises IllegalTransition.
"""

from enum import StrEnum

from django.utils.translation import gettext_lazy as _

from apps.core.errors import DomainError
from apps.requests.models import FoodRequest

S = FoodRequest.Status


class Actor(StrEnum):
    DONOR = "donor"
    RECIPIENT = "recipient"
    SYSTEM = "system"  # the clock (expiry) or the listing being closed


# target status -> who may move a request there -> from which statuses
TRANSITIONS: dict[str, dict[Actor, frozenset[str]]] = {
    S.ACCEPTED: {Actor.DONOR: frozenset({S.PENDING})},
    S.DECLINED: {Actor.DONOR: frozenset({S.PENDING}), Actor.SYSTEM: frozenset({S.PENDING})},
    S.CANCELLED: {Actor.RECIPIENT: frozenset({S.PENDING, S.ACCEPTED}), Actor.DONOR: frozenset({S.ACCEPTED})},
    S.COLLECTED: {Actor.DONOR: frozenset({S.ACCEPTED}), Actor.RECIPIENT: frozenset({S.ACCEPTED})},
    S.COMPLETED: {Actor.DONOR: frozenset({S.ACCEPTED, S.COLLECTED}), Actor.RECIPIENT: frozenset({S.COLLECTED})},
    S.NO_SHOW: {Actor.DONOR: frozenset({S.ACCEPTED})},
    S.EXPIRED: {Actor.SYSTEM: frozenset({S.PENDING})},
}
# Moving into one of these gives the held quantity back to the listing.
RELEASES_STOCK = frozenset({S.DECLINED, S.CANCELLED, S.NO_SHOW, S.EXPIRED})
# Requests in these statuses hold part of the listing's quantity.
HOLDING = frozenset({S.PENDING, S.ACCEPTED, S.COLLECTED, S.COMPLETED})
# Requests still in progress, in the order they happen. A tuple, so metrics list them the same way every run.
OPEN = (S.PENDING, S.ACCEPTED, S.COLLECTED)
# Contact details are shared between donor and recipient in these statuses.
SHARED = frozenset({S.ACCEPTED, S.COLLECTED, S.COMPLETED})
FINAL = frozenset({S.DECLINED, S.CANCELLED, S.NO_SHOW, S.EXPIRED, S.COMPLETED})


class IllegalTransition(DomainError):
    pass


def allowed(current: str, target: str, actor: Actor) -> bool:
    return current in TRANSITIONS.get(target, {}).get(actor, frozenset())


def check(current: str, target: str, actor: Actor) -> None:
    if target not in TRANSITIONS:
        raise IllegalTransition(_("That is not a valid status."))
    if actor not in TRANSITIONS[target]:
        raise IllegalTransition(
            _("The %(actor)s cannot mark a request as %(status)s.")
            % {"actor": ACTOR_LABELS[actor], "status": str(S(target).label).lower()}
        )
    if not allowed(current, target, actor):
        raise IllegalTransition(
            _("A request that is %(current)s cannot be marked %(status)s.")
            % {"current": str(S(current).label).lower(), "status": str(S(target).label).lower()}
        )


def next_statuses(current: str, actor: Actor) -> list[str]:
    """The statuses this person can move the request to now (used to show the right buttons)."""
    return [target for target in TRANSITIONS if allowed(current, target, actor)]


ACTOR_LABELS = {Actor.DONOR: _("donor"), Actor.RECIPIENT: _("recipient"), Actor.SYSTEM: _("system")}
