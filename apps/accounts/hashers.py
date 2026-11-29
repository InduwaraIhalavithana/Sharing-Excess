"""Read v2 passwords (passlib's `$pbkdf2-sha256$rounds$salt$hash`) so v2 accounts can sign in.

Imported hashes are stored as `passlib_pbkdf2_sha256$<rounds>$<salt>$<hash>`. Because Argon2 is first in
PASSWORD_HASHERS, Django rehashes the password with Argon2 at the next successful sign-in.
"""

import base64
import hashlib
import hmac

from django.contrib.auth.hashers import BasePasswordHasher
from django.utils.translation import gettext_noop as _


def ab64_decode(data: str) -> bytes:
    """passlib's "adapted base64": '.' instead of '+', no padding."""
    data = data.replace(".", "+")
    return base64.b64decode(data + "=" * (-len(data) % 4))


def ab64_encode(raw: bytes) -> str:
    return base64.b64encode(raw).decode().rstrip("=").replace("+", ".")


def from_passlib(passlib_hash: str) -> str:
    """Turn a v2 hash into this hasher's stored form."""
    parts = passlib_hash.split("$")
    if len(parts) != 5 or parts[0] or parts[1] != "pbkdf2-sha256" or not parts[2].isdigit():
        raise ValueError("not a passlib pbkdf2-sha256 hash")
    _empty, _scheme, rounds, salt, checksum = parts
    return f"{PasslibPBKDF2SHA256Hasher.algorithm}${rounds}${salt}${checksum}"


class PasslibPBKDF2SHA256Hasher(BasePasswordHasher):  # NOSONAR  standard PBKDF2-SHA256, only to verify v2 hashes
    algorithm = "passlib_pbkdf2_sha256"

    def encode(self, password, salt, iterations=29000):  # only used by tests; real hashes come from v2
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), ab64_decode(salt), iterations, 32)
        return f"{self.algorithm}${iterations}${salt}${ab64_encode(digest)}"

    def decode(self, encoded):
        algorithm, rounds, salt, checksum = encoded.split("$", 3)
        assert algorithm == self.algorithm
        return {"algorithm": algorithm, "iterations": int(rounds), "salt": salt, "hash": checksum}

    def verify(self, password, encoded):
        parts = self.decode(encoded)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), ab64_decode(parts["salt"]), parts["iterations"], 32)
        return hmac.compare_digest(ab64_encode(digest), parts["hash"])

    def safe_summary(self, encoded):
        parts = self.decode(encoded)
        return {_("algorithm"): parts["algorithm"], _("iterations"): parts["iterations"]}

    def must_update(self, encoded):
        return True

    def harden_runtime(self, password, encoded):
        pass
