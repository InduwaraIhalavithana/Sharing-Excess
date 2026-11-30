"""US-34: v2 data moves to v3. A fake v2 source stands in for the database; the rows have v2's real columns."""

from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth.hashers import check_password
from django.core.management import call_command
from django.core.management.base import CommandError
from PIL import Image

from apps.accounts.models import User
from apps.core.models import ImportedRecord
from apps.events.models import CommunityEvent, EventSignup, EventSubscriber
from apps.feedback.models import Feedback
from apps.listings.models import Listing
from apps.organisations.models import NgoProfile
from apps.pages import v2_import
from apps.pages.v2_import import V2_TZ, Importer
from apps.ratings.models import Rating
from apps.reports.models import Report
from apps.requests.models import FoodRequest
from tests.unit.test_hashers import V2_HASH, V2_PASSWORD

pytestmark = pytest.mark.django_db
WHEN = datetime(2026, 10, 8, 7, 12, 49)  # naive, Sri Lanka time, as v2 stored it


def person(id, email, role, **extra):
    row = {
        "id": id,
        "name": extra.pop("name", "Person " + str(id)),
        "email": email,
        "password": V2_HASH,
        "role": role,
        "phone_number": "0771234567",
        "location": "Main Street",
        "district": "Kandy",
        "status": "active",
        "notify_districts": [],
        "notify_food_types": [],
        "notify_email": True,
        "org_name": None,
        "org_description": None,
        "org_logo": None,
        "avatar": None,
        "ngo_status": None,
        "created_at": WHEN,
    }
    row.update(extra)
    return row


def v2_rows():
    return {
        "users": [
            person(305, "old-admin@e2e.example.test", "admin"),
            person(5811, "Donor@E2E.example.test", "donor", district="Galle", avatar="/uploads/avatar_a.png"),
            person(
                7,
                "ngo@e2e.example.test",
                "ngo",
                org_name="Food Bank Kandy",
                org_description="We feed families.",
                org_logo="/uploads/logo.png",
                ngo_status="approved",
            ),
            person(
                8,
                "new@e2e.example.test",
                "recipient",
                status="pending",
                notify_districts=["Kandy", "Matale", "Nowhere"],
                notify_food_types=["bakery"],
                notify_email=False,
            ),
            person(9, "banned@e2e.example.test", "recipient", status="suspended", password="not-a-hash"),
        ],
        "food_listings": [
            {
                "id": 1,
                "donor_id": 5811,
                "food_name": "Rice and curry",
                "description": "From a dana",
                "category": "cooked_meals",
                "quantity_total": Decimal("10"),
                "quantity_available": Decimal("8"),
                "unit": "portions",
                "district": "Galle",
                "area": None,
                "pickup_address": "12 Temple Road",
                "contact_phone": None,
                "expires_at": datetime(2026, 10, 9, 18, 0),
                "prepared_at": None,
                "fulfilment": "pickup",
                "images": ["/uploads/food.png", "/uploads/missing.png"],
                "safety_confirmed": True,
                "status": "active",
                "created_at": WHEN,
                "updated_at": None,
            },
            {**_listing_stub(2), "donor_id": 305},  # owned by the admin, who is not moved
        ],
        "food_requests": [
            {
                "id": 11,
                "recipient_id": 8,
                "listing_id": 1,
                "quantity_requested": Decimal("2"),
                "message": "Thank you",
                "status": "completed",
                "decline_reason": None,
                "responded_at": WHEN,
                "collected_at": WHEN,
                "completed_at": WHEN,
                "created_at": WHEN,
                "updated_at": WHEN,
            }
        ],
        "ratings": [
            {
                "id": 21,
                "request_id": 11,
                "rater_id": 8,
                "ratee_id": 5811,
                "score": 5,
                "comment": None,
                "created_at": WHEN,
            }
        ],
        "community_events": [
            {
                "id": 31,
                "title": "Food drive",
                "description": "",
                "location": "Town hall",
                "district": "Kandy",
                "event_type": "food_drive",
                "starts_at": datetime(2026, 12, 1, 9, 0),
                "ends_at": None,
                "capacity": 20,
                "images": ["/uploads/event.png"],
                "contact_name": "Nimal",
                "contact_phone": "0812345678",
                "contact_email": None,
                "status": "published",
                "owner_id": 7,
                "created_at": WHEN,
            },
            {**_event_stub(32), "owner_id": None},
        ],
        "event_signups": [{"id": 41, "event_id": 31, "user_id": 8, "created_at": WHEN}],
        "event_subscribers": [{"id": 51, "email": "Fan@e2e.example.test", "created_at": WHEN}],
        "reports": [
            {
                "id": 61,
                "reporter_id": 8,
                "target_type": "event",
                "target_id": 31,
                "reason": "Wrong date",
                "status": "dismissed",
                "admin_note": "Fixed",
                "created_at": WHEN,
                "updated_at": WHEN,
            },
            {
                "id": 62,
                "reporter_id": 8,
                "target_type": "listing",
                "target_id": 2,
                "reason": "x",
                "status": "open",
                "admin_note": None,
                "created_at": WHEN,
                "updated_at": None,
            },
        ],
        "feedback": [
            {
                "id": 71,
                "request_id": 11,
                "recipient_id": 8,
                "comment": "Great",
                "rating": 5,
                "image_path": None,
                "admin_reply": "Thanks!",
                "feedback_status": "resolved",
                "created_at": WHEN,
            },
            {**_feedback_stub(72), "recipient_id": 305},
        ],
    }


def _listing_stub(id):
    return {
        "id": id,
        "food_name": "Bread",
        "category": "bakery",
        "quantity_total": Decimal("1"),
        "quantity_available": Decimal("1"),
        "unit": "loaves",
        "district": "Kandy",
        "expires_at": datetime(2026, 10, 9, 18, 0),
        "fulfilment": "pickup",
        "safety_confirmed": True,
        "status": "active",
    }


def _event_stub(id):
    return {"id": id, "title": "Orphan", "location": "x", "district": "Kandy", "event_type": "other",
            "starts_at": datetime(2026, 12, 2, 9, 0), "status": "published"}  # fmt: skip


def _feedback_stub(id):
    return {"id": id, "comment": "From the admin", "request_id": None}


class FakeSource:
    def __init__(self, rows):
        self.data = rows

    def rows(self, table):
        return list(self.data.get(table, []))

    def close(self):
        pass


@pytest.fixture
def uploads(tmp_path):
    folder = tmp_path / "uploads"
    folder.mkdir()
    for name in ("avatar_a.png", "logo.png", "food.png", "event.png"):
        Image.new("RGB", (40, 30), (200, 120, 40)).save(folder / name, "PNG")
    return folder


def run(uploads, rows=None, **kw):
    return Importer(FakeSource(rows or v2_rows()), uploads, **kw).run()


def test_everything_moves_and_old_passwords_work(kandy, uploads, client, settings):
    result = run(uploads)

    assert result.added["users"] == 4
    assert not User.objects.filter(email="old-admin@e2e.example.test").exists()
    donor = User.objects.get(email="donor@e2e.example.test")
    assert donor.role == "donor" and donor.district.name == "Galle" and donor.phone == "0771234567"
    assert donor.avatar.name.endswith(".webp")
    assert donor.date_joined == WHEN.replace(tzinfo=V2_TZ)
    assert check_password(V2_PASSWORD, donor.password)

    ngo = User.objects.get(email="ngo@e2e.example.test")
    assert ngo.avatar  # the NGO's logo is its photo
    assert ngo.ngo_profile.org_name == "Food Bank Kandy" and ngo.ngo_profile.status == NgoProfile.Status.APPROVED

    new = User.objects.get(email="new@e2e.example.test")
    assert not EmailAddress.objects.get(user=new).verified  # never entered the v2 sign-up code
    assert sorted(d.name for d in new.alert_districts.all()) == ["Kandy", "Matale"]
    assert new.alert_categories == ["bakery"] and new.alert_email is False

    banned = User.objects.get(email="banned@e2e.example.test")
    assert banned.is_suspended and not banned.has_usable_password()

    listing = Listing.objects.get(title="Rice and curry")
    assert listing.donor == donor and listing.area == "Galle" and listing.quantity_available == Decimal("8")
    assert listing.public_point == listing.district.centroid
    assert listing.expires_at == datetime(2026, 10, 9, 18, 0, tzinfo=V2_TZ)
    assert listing.images.count() == 1  # the missing photo is noted, not fatal
    assert any("missing.png" in note for note in result.notes)
    assert Listing.objects.count() == 1  # the admin's listing is not moved

    request = FoodRequest.objects.get()
    assert request.recipient == new and request.status == "completed"
    assert Rating.objects.get().ratee == donor
    event = CommunityEvent.objects.get()
    assert event.owner == ngo and event.images.count() == 1
    assert EventSignup.objects.get().user == new
    assert EventSubscriber.objects.get().email == "fan@e2e.example.test"
    report = Report.objects.get()
    assert report.target_id == event.pk and report.resolved_at is not None
    assert Feedback.objects.get().status == "resolved"
    assert result.skipped["food_listings"] == 1 and result.skipped["community_events"] == 1
    assert result.skipped["reports"] == 1 and result.skipped["feedback"] == 1

    # signing in with the v2 password works, and upgrades it to Argon2
    settings.PASSWORD_HASHERS = [h for h in settings.PASSWORD_HASHERS if "MD5" not in h]
    response = client.post("/en/accounts/login/", {"login": "donor@e2e.example.test", "password": V2_PASSWORD})
    assert response.status_code == 302
    donor.refresh_from_db()
    assert donor.password.startswith("argon2$")


def test_running_again_adds_nothing(kandy, uploads):
    run(uploads)
    counts = (User.objects.count(), Listing.objects.count(), ImportedRecord.objects.count())

    again = run(uploads)

    assert sum(again.added.values()) == 0
    assert (User.objects.count(), Listing.objects.count(), ImportedRecord.objects.count()) == counts


def test_an_existing_v3_account_is_linked_not_changed(make_user, uploads):
    mine = make_user(
        email="donor@e2e.example.test", role=User.Role.DONOR, name="Already here", password="a-different-pass-456"
    )

    result = run(uploads)

    mine.refresh_from_db()
    assert mine.name == "Already here" and not check_password(V2_PASSWORD, mine.password)
    assert Listing.objects.get(title="Rice and curry").donor == mine  # their v2 listing still comes across
    assert result.skipped["users"] == 2  # the admin, and this one


def test_dry_run_writes_no_photos(kandy, uploads, settings):
    result = run(uploads, dry_run=True)

    assert result.added["photos"] == 5
    assert not any(Path(settings.MEDIA_ROOT).rglob("*.webp"))


def test_photo_paths_cannot_leave_the_uploads_folder(kandy, uploads, tmp_path):
    Image.new("RGB", (4, 4)).save(tmp_path / "secret.png", "PNG")
    rows = v2_rows()
    rows["users"][1]["avatar"] = "/uploads/../secret.png"

    run(uploads, rows)

    assert not User.objects.get(email="donor@e2e.example.test").avatar


@pytest.fixture
def fake_db(monkeypatch):
    monkeypatch.setattr(v2_import, "PostgresSource", lambda dsn: FakeSource(v2_rows()))
    from apps.pages.management.commands import import_v2

    monkeypatch.setattr(import_v2, "PostgresSource", lambda dsn: FakeSource(v2_rows()))


def test_command_is_a_dry_run_unless_committed(kandy, uploads, fake_db, capsys, settings):
    settings.DEBUG = True
    call_command("import_v2", source="postgresql://v2", uploads=str(uploads))
    assert User.objects.count() == 0
    assert "Dry run" in capsys.readouterr().out

    call_command("import_v2", source="postgresql://v2", uploads=str(uploads), commit=True)
    assert User.objects.filter(email="donor@e2e.example.test").exists()


def test_command_refuses_production_without_the_flag(kandy, uploads, fake_db, settings):
    settings.DEBUG = False
    with pytest.raises(CommandError, match="production"):
        call_command("import_v2", source="postgresql://v2", commit=True)
    call_command("import_v2", source="postgresql://v2", uploads=str(uploads), commit=True, production=True)
    assert User.objects.filter(email="donor@e2e.example.test").exists()


def test_command_needs_a_source_and_a_real_uploads_folder(fake_db, monkeypatch):
    monkeypatch.delenv("V2_DATABASE_URL", raising=False)
    with pytest.raises(CommandError, match="--source"):
        call_command("import_v2", source="")
    with pytest.raises(CommandError, match="Uploads folder"):
        call_command("import_v2", source="postgresql://v2", uploads="/no/such/folder")


def test_demo_sessions_sign_in_the_demo_accounts(kandy, settings, tmp_path):
    import json

    from django.contrib.sessions.backends.cached_db import SessionStore

    settings.DEBUG = True
    call_command("seed_demo")
    out = tmp_path / "sessions.json"
    call_command("demo_sessions", str(out))

    sessions = json.loads(out.read_text())
    assert set(sessions) == {"donor", "recipient", "ngo"}
    donor = User.objects.get(email="hilltop@demo.example.test")
    assert SessionStore(session_key=sessions["donor"]).load()["_auth_user_id"] == str(donor.pk)
    assert FoodRequest.objects.filter(listing__donor=donor, status="pending").count() >= 1


def test_demo_sessions_refuse_production(settings, tmp_path):
    settings.DEBUG = False
    with pytest.raises(CommandError, match="DEBUG"):
        call_command("demo_sessions", str(tmp_path / "x.json"))
