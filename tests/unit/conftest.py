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
    # Transactional tests (test_race.py) empty every table afterwards, districts included; load them again.
    if not District.objects.exists():
        call_command("load_districts", verbosity=0)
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


# ---------- Phase 2: the core domain ----------
import io  # noqa: E402
from datetime import timedelta  # noqa: E402
from decimal import Decimal  # noqa: E402

from django.core.files.uploadedfile import SimpleUploadedFile  # noqa: E402
from django.utils import timezone  # noqa: E402
from PIL import Image  # noqa: E402

from apps.organisations.models import NgoProfile  # noqa: E402


@pytest.fixture(autouse=True)
def _media_in_tmp(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


def photo(name: str = "food.png") -> SimpleUploadedFile:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (90, 160, 60)).save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


@pytest.fixture
def donor(make_user) -> User:
    return make_user(email="donor@e2e.example.test", role=User.Role.DONOR, name="Dana Donor")


@pytest.fixture
def recipient(make_user) -> User:
    return make_user(email="recipient@e2e.example.test", role=User.Role.RECIPIENT, name="Ravi Recipient")


@pytest.fixture
def make_ngo(make_user):
    def make(email="ngo@e2e.example.test", status=NgoProfile.Status.APPROVED, org_name="Food Bank Kandy") -> User:
        user = make_user(email=email, role=User.Role.NGO, name="Nimal NGO")
        NgoProfile.objects.create(user=user, org_name=org_name, status=status)
        return user

    return make


@pytest.fixture
def admin_user(make_user) -> User:
    return make_user(email="admin@e2e.example.test", role=User.Role.ADMIN, is_staff=True, is_superuser=True)


@pytest.fixture
def make_listing(db, donor, kandy):
    from apps.listings.services import ListingInput, create_listing

    def make(owner=None, quantity="10", hours=6, district=None, **extra):
        data = ListingInput(
            title=extra.pop("title", "Rice and curry"),
            category=extra.pop("category", "cooked_meals"),
            unit=extra.pop("unit", "portions"),
            quantity=quantity,
            district=district or kandy,
            area=extra.pop("area", "Peradeniya"),
            expires_at=extra.pop("expires_at", timezone.now() + timedelta(hours=hours)),
            fulfilment=extra.pop("fulfilment", "pickup"),
            safety_confirmed=extra.pop("safety_confirmed", True),
            pickup_address=extra.pop("pickup_address", "12 Temple Road"),
            contact_phone=extra.pop("contact_phone", "0771234567"),
            **extra,
        )
        return create_listing(owner or donor, data, [photo()])

    return make


def dec(value) -> Decimal:
    return Decimal(str(value))


@pytest.fixture(autouse=True)
def _english_by_default():
    """A request to /si/ or /ta/ leaves that language active in the thread; start every test in English."""
    from django.utils import translation

    translation.activate("en")
    yield
    translation.deactivate()
