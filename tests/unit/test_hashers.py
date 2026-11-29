"""v2 accounts keep their passwords. The vector was made with v2's own passlib from a throwaway password."""

import pytest
from django.contrib.auth.hashers import check_password, identify_hasher

from apps.accounts.hashers import PasslibPBKDF2SHA256Hasher, from_passlib

V2_HASH = "$pbkdf2-sha256$29000$djMtdGVzdC1zYWx0LTEyMw$jeBOa5oMhcmSFND.aL0f3LaLsvdDMqJ/osDVJYvf.rI"
V2_PASSWORD = "throwaway-pass-123"


def test_v2_hash_is_converted_and_verifies():
    stored = from_passlib(V2_HASH)
    assert stored.startswith("passlib_pbkdf2_sha256$29000$")
    assert isinstance(identify_hasher(stored), PasslibPBKDF2SHA256Hasher)
    assert check_password(V2_PASSWORD, stored)
    assert not check_password("wrong-password", stored)


def test_other_schemes_are_refused():
    with pytest.raises(ValueError, match="not a passlib"):
        from_passlib("$argon2id$v=19$m=65536,t=3,p=4$abc$def")


@pytest.mark.django_db
def test_signing_in_upgrades_the_hash_to_argon2(client, make_user, settings):
    settings.PASSWORD_HASHERS = [h for h in settings.PASSWORD_HASHERS if "MD5" not in h]  # real order: Argon2 first
    user = make_user(email="v2@example.com")
    user.password = from_passlib(V2_HASH)
    user.save(update_fields=["password"])

    response = client.post("/en/accounts/login/", {"login": "v2@example.com", "password": V2_PASSWORD})

    assert response.status_code == 302
    user.refresh_from_db()
    assert user.password.startswith("argon2$")
