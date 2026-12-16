"""Contact phone check for Sri Lankan numbers: `+94` or `0` followed by 9 digits; spaces and dashes may separate them.

Used on input only (post food, edit food, events, profile settings). Numbers saved earlier are never re-checked."""

import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

_SEPARATORS = re.compile(r"[ \-]")
_NUMBER = re.compile(r"(?:\+94|0)[0-9]{9}")  # [0-9] on purpose: \d would also accept Arabic-Indic digits


def validate_phone(value: str) -> None:
    if not _NUMBER.fullmatch(_SEPARATORS.sub("", value.strip())):
        raise ValidationError(_("Enter a Sri Lankan phone number, like 077 123 4567 or +94 77 123 4567."), code="phone")
