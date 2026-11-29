import pytest
from django.core.management import call_command

from apps.accounts.models import User
from apps.geo.models import District


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    """Load the 25 districts once for the whole test run."""
    with django_db_blocker.unblock():
        call_command("load_districts", verbosity=0)


@pytest.fixture
def kandy(db) -> District:
    return District.objects.get(name="Kandy")


@pytest.fixture
def make_user(db, kandy):
    def make(email="person@example.com", password="throwaway-pass-123", role=User.Role.RECIPIENT, **extra) -> User:
        from allauth.account.models import EmailAddress

        user = User.objects.create_user(
            email=email,
            password=password,
            name=extra.pop("name", "Test Person"),
            role=role,
            district=extra.pop("district", kandy),
            **extra,
        )
        EmailAddress.objects.create(user=user, email=user.email, verified=True, primary=True)
        return user

    return make
