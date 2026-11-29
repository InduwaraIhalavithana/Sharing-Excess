"""Errors raised by services when a rule is broken. The message is translated and safe to show to the person;
views turn `code` into the HTTP status (invalid 400, forbidden 403, not_found 404, conflict 409)."""

from django.utils.functional import Promise


class DomainError(Exception):
    code = "invalid"

    def __init__(self, message: str | Promise):
        super().__init__(str(message))
        self.message = message


class NotAllowed(DomainError):
    code = "forbidden"


class NotFound(DomainError):
    code = "not_found"


class Conflict(DomainError):
    code = "conflict"
