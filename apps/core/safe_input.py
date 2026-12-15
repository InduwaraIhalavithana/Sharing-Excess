"""Odd input that must never become a server error: NUL bytes (PostgreSQL cannot store them), digits that are not
0-9 (`"\u00b2".isdigit()` is true but `int()` fails), and line breaks in text that ends up in an email header."""

import re

_CONTROL = re.compile(r"[\x00-\x1f\x7f\x85\u2028\u2029]+")


def has_nul(*values: str) -> bool:
    return any("\x00" in v for v in values)


def ascii_int(text: str, *, max_digits: int = 18) -> int | None:
    """The number in `text` if it is only the digits 0-9 (and not absurdly long), else None."""
    if text.isascii() and text.isdigit() and len(text) <= max_digits:
        return int(text)
    return None


def one_line(text: str) -> str:
    """Control characters and line breaks become one space, so the text is safe in an email subject."""
    return _CONTROL.sub(" ", text).strip()
