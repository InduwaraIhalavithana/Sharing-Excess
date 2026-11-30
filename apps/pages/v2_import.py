"""Move v2's data into v3 (`manage.py import_v2`).

What moves: accounts (with their v2 password, so nobody signs up again), profile photos and NGO logos, NGO
profiles, food alert choices, listings and their photos, requests, ratings, reports, events with photos, sign-ups,
event subscribers and feedback.

What does not:
- v2 admin accounts. v3 has a single admin made by `manage.py create_admin` from .env; nothing of the old admin's
  password comes across.
- notifications (short-lived messages about things that already happened), sign-up codes, v2's free-text
  "location" line (v3 asks for a district instead).

Every v2 row that was moved is remembered in `core.ImportedRecord`, so running the import again only adds what is
new. An account whose email already exists in v3 is linked, not changed.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from allauth.account.models import EmailAddress
from django.contrib.auth.hashers import make_password
from django.core.files import File
from django.db import models, transaction

from apps.accounts.hashers import from_passlib
from apps.accounts.models import User
from apps.core.errors import DomainError
from apps.core.images import to_webp
from apps.core.models import ImportedRecord
from apps.events.models import CommunityEvent, EventImage, EventSignup, EventSubscriber
from apps.feedback.models import Feedback
from apps.geo.models import District
from apps.listings.models import Listing, ListingImage
from apps.organisations.models import NgoProfile
from apps.ratings.models import Rating
from apps.reports.models import Report
from apps.requests.models import FoodRequest

V2_TZ = ZoneInfo("Asia/Colombo")  # v2 stored local Sri Lanka time without a zone (its server ran on Asia/Colombo)
TABLES = (
    "users",
    "food_listings",
    "food_requests",
    "ratings",
    "community_events",
    "event_signups",
    "event_subscribers",
    "reports",  # after everything a report can point at
    "feedback",
)


class Source(Protocol):
    def rows(self, table: str) -> Iterable[dict[str, Any]]: ...


class PostgresSource:
    """Reads a v2 database, for example a copy restored from `pg_dump`. Read-only: it never writes to v2."""

    def __init__(self, dsn: str) -> None:
        import psycopg
        from psycopg.rows import dict_row

        self.conn = psycopg.connect(dsn, row_factory=dict_row, autocommit=True)
        self.conn.read_only = True

    def rows(self, table: str) -> Iterator[dict[str, Any]]:
        if table not in TABLES:
            raise ValueError(table)
        with self.conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {table} ORDER BY id")  # noqa: S608  table names come from TABLES only
            yield from cur

    def close(self) -> None:
        self.conn.close()


@dataclass
class Result:
    added: Counter = field(default_factory=Counter)
    skipped: Counter = field(default_factory=Counter)
    notes: list[str] = field(default_factory=list)

    def skip(self, what: str, why: str) -> None:
        self.skipped[what] += 1
        self.notes.append(f"{what}: {why}")


def aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return when(value)


def when(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=V2_TZ)


class Importer:
    def __init__(self, source: Source, uploads: Path | None = None, *, dry_run: bool = False) -> None:
        self.source = source
        self.uploads = uploads
        self.dry_run = dry_run  # photos are checked but not written, since files are not rolled back
        self.result = Result()
        self.districts = {d.name.lower(): d for d in District.objects.all()}
        self.map: dict[str, dict[int, int]] = {t: {} for t in TABLES}
        for rec in ImportedRecord.objects.all():
            self.map.setdefault(rec.source, {})[rec.source_id] = rec.target_id
        self.admin = User.objects.filter(role=User.Role.ADMIN).order_by("pk").first()

    # -- helpers ----------------------------------------------------------------------------------------------

    def remember(self, table: str, v2_id: int, obj: models.Model) -> None:
        ImportedRecord.objects.create(source=table, source_id=v2_id, target_id=obj.pk)
        self.map[table][v2_id] = obj.pk
        self.result.added[table] += 1

    def done(self, table: str, v2_id: int) -> bool:
        return v2_id in self.map[table]

    def user_id(self, v2_id: int | None) -> int | None:
        return self.map["users"].get(v2_id) if v2_id is not None else None

    def district(self, name: str | None) -> District | None:
        return self.districts.get((name or "").strip().lower())

    def photo(self, path: str | None, max_side: int, quality: int = 80):
        """A v2 upload ("/uploads/x.webp") re-encoded through v3's photo cleaning. None when it is missing."""
        if not path or self.uploads is None:
            return None
        file = self.uploads / Path(path).name  # only the file name: never follow a path out of the uploads folder
        if not file.is_file():
            self.result.notes.append(f"photo not found: {file.name}")
            return None
        with file.open("rb") as fh:
            try:
                cleaned = to_webp(File(fh, name=file.name), max_side, quality)  # type: ignore[arg-type]
            except DomainError:
                self.result.notes.append(f"photo could not be read: {file.name}")
                return None
        self.result.added["photos"] += 1
        return None if self.dry_run else cleaned

    @staticmethod
    def keep_times(obj: models.Model, **times: datetime | None) -> None:
        """auto_now_add/auto_now fields are set on save; put back the v2 times afterwards."""
        values = {k: aware(v) for k, v in times.items() if v is not None}
        if values:
            type(obj)._default_manager.filter(pk=obj.pk).update(**values)

    # -- tables -----------------------------------------------------------------------------------------------

    def run(self) -> Result:
        with transaction.atomic():
            for table in TABLES:
                getattr(self, f"_{table}")(self.source.rows(table))
        return self.result

    def _users(self, rows: Iterable[dict]) -> None:
        for row in rows:
            if self.done("users", row["id"]):
                continue
            email = row["email"].strip().lower()
            if row["role"] == "admin":
                self.result.skip("users", f"admin account {email} (v3's admin comes from create_admin)")
                continue
            existing = User.objects.filter(email=email).first()
            if existing is not None:
                ImportedRecord.objects.create(source="users", source_id=row["id"], target_id=existing.pk)
                self.map["users"][row["id"]] = existing.pk
                self.result.skip("users", f"{email} already has a v3 account; linked, not changed")
                continue
            try:
                password = from_passlib(row["password"])
            except ValueError:
                password = make_password(None)  # unusable: the person sets a new one with "Forgot your password?"
                self.result.notes.append(f"{email}: password not in a known format; they need a reset")
            district = self.district(row.get("district"))
            user = User(
                email=email,
                name=(row["name"] or email.split("@")[0]).strip()[:120],
                role=row["role"],
                district=district,
                phone=(row.get("phone_number") or "").strip()[:20],
                is_suspended=row["status"] == "suspended",
                alert_categories=list(row.get("notify_food_types") or []),
                alert_email=bool(row.get("notify_email", True)),
                password=password,
            )
            photo = self.photo(
                (row.get("org_logo") or row.get("avatar")) if row["role"] == "ngo" else row.get("avatar"), 320
            )
            if photo:
                user.avatar = photo  # type: ignore[assignment]
            user.save()
            alert_districts = [d for d in (self.district(n) for n in row.get("notify_districts") or []) if d]
            if alert_districts:
                user.alert_districts.set(alert_districts)
            # "pending" in v2 = the sign-up code was never entered; allauth asks them to confirm the address
            EmailAddress.objects.create(user=user, email=email, primary=True, verified=row["status"] != "pending")
            if row["role"] == "ngo":
                profile = NgoProfile.objects.create(
                    user=user,
                    org_name=(row.get("org_name") or user.name)[:200],
                    description=row.get("org_description") or "",
                    status=row.get("ngo_status") or NgoProfile.Status.PENDING,
                )
                self.keep_times(profile, created_at=row.get("created_at"))
            self.keep_times(user, date_joined=row.get("created_at"))
            self.remember("users", row["id"], user)

    def _food_listings(self, rows: Iterable[dict]) -> None:
        for row in rows:
            if self.done("food_listings", row["id"]):
                continue
            donor = self.user_id(row["donor_id"])
            district = self.district(row["district"])
            if donor is None or district is None:
                self.result.skip("food_listings", f"listing {row['id']}: donor or district not found")
                continue
            listing = Listing.objects.create(
                donor_id=donor,
                title=row["food_name"][:120],
                description=(row.get("description") or "")[:2000],
                category=row["category"],
                unit=row["unit"],
                quantity_total=Decimal(row["quantity_total"]),
                quantity_available=Decimal(row["quantity_available"]),
                district=district,
                area=(row.get("area") or district.name)[:120],
                pickup_address=(row.get("pickup_address") or "")[:500],
                contact_phone=(row.get("contact_phone") or "")[:20],
                public_point=district.centroid,  # v2 kept no map position: the district's centre, as v3 does
                prepared_at=aware(row.get("prepared_at")),
                expires_at=when(row["expires_at"]),
                fulfilment=row["fulfilment"],
                safety_confirmed=row["safety_confirmed"],
                status=row["status"],
            )
            for position, path in enumerate(row.get("images") or [], start=1):
                full, thumb = self.photo(path, 1600), self.photo(path, 640, 75)
                if full and thumb:
                    ListingImage.objects.create(listing=listing, image=full, thumbnail=thumb, position=position)
            self.keep_times(listing, created_at=row.get("created_at"), updated_at=row.get("updated_at"))
            self.remember("food_listings", row["id"], listing)

    def _food_requests(self, rows: Iterable[dict]) -> None:
        for row in rows:
            if self.done("food_requests", row["id"]):
                continue
            recipient = self.user_id(row["recipient_id"])
            listing = self.map["food_listings"].get(row["listing_id"])
            if recipient is None or listing is None:
                self.result.skip("food_requests", f"request {row['id']}: person or listing not found")
                continue
            request = FoodRequest.objects.create(
                recipient_id=recipient,
                listing_id=listing,
                quantity=Decimal(row["quantity_requested"]),
                message=(row.get("message") or "")[:500],
                status=row["status"],
                decline_reason=(row.get("decline_reason") or "")[:500],
                responded_at=aware(row.get("responded_at")),
                collected_at=aware(row.get("collected_at")),
                completed_at=aware(row.get("completed_at")),
            )
            self.keep_times(request, created_at=row.get("created_at"), updated_at=row.get("updated_at"))
            self.remember("food_requests", row["id"], request)

    def _ratings(self, rows: Iterable[dict]) -> None:
        for row in rows:
            if self.done("ratings", row["id"]):
                continue
            request = self.map["food_requests"].get(row["request_id"])
            rater, ratee = self.user_id(row["rater_id"]), self.user_id(row["ratee_id"])
            if request is None or rater is None or ratee is None:
                self.result.skip("ratings", f"rating {row['id']}: request or people not found")
                continue
            rating = Rating.objects.create(
                request_id=request,
                rater_id=rater,
                ratee_id=ratee,
                score=row["score"],
                comment=(row.get("comment") or "")[:1000],
            )
            self.keep_times(rating, created_at=row.get("created_at"))
            self.remember("ratings", row["id"], rating)

    def _target_id(self, target_type: str, v2_id: int) -> int | None:
        table = {
            "listing": "food_listings",
            "user": "users",
            "event": "community_events",
            "request": "food_requests",
        }.get(target_type)
        return self.map[table].get(v2_id) if table else None

    def _reports(self, rows: Iterable[dict]) -> None:
        for row in rows:
            if self.done("reports", row["id"]):
                continue
            target = self._target_id(row["target_type"], row["target_id"])
            if target is None:
                self.result.skip("reports", f"report {row['id']}: what it reports was not moved")
                continue
            report = Report.objects.create(
                reporter_id=self.user_id(row.get("reporter_id")),
                target_type=row["target_type"],
                target_id=target,
                reason=row["reason"][:1000],
                status=row["status"],
                admin_note=row.get("admin_note") or "",
                resolved_at=aware(row.get("updated_at")) if row["status"] != "open" else None,
            )
            self.keep_times(report, created_at=row.get("created_at"))
            self.remember("reports", row["id"], report)

    def _community_events(self, rows: Iterable[dict]) -> None:
        for row in rows:
            if self.done("community_events", row["id"]):
                continue
            owner = self.user_id(row.get("owner_id"))
            district = self.district(row["district"])
            if owner is None or district is None:
                self.result.skip("community_events", f"event {row['id']}: organiser or district not found")
                continue
            event = CommunityEvent.objects.create(
                owner_id=owner,
                title=row["title"][:160],
                description=(row.get("description") or "")[:4000],
                type=row["event_type"],
                district=district,
                location=row["location"][:200],
                starts_at=when(row["starts_at"]),
                ends_at=aware(row.get("ends_at")),
                capacity=row.get("capacity"),
                contact_phone=(row.get("contact_phone") or "")[:20],
                contact_email=row.get("contact_email") or "",
                status=row["status"],
            )
            for position, path in enumerate(row.get("images") or [], start=1):
                image = self.photo(path, 1600)
                if image:
                    EventImage.objects.create(event=event, image=image, position=position)
            self.keep_times(event, created_at=row.get("created_at"))
            self.remember("community_events", row["id"], event)

    def _event_signups(self, rows: Iterable[dict]) -> None:
        for row in rows:
            if self.done("event_signups", row["id"]):
                continue
            event, user = self.map["community_events"].get(row["event_id"]), self.user_id(row["user_id"])
            if event is None or user is None:
                self.result.skip("event_signups", f"sign-up {row['id']}: event or person not found")
                continue
            signup, _created = EventSignup.objects.get_or_create(event_id=event, user_id=user)
            self.keep_times(signup, created_at=row.get("created_at"))
            self.remember("event_signups", row["id"], signup)

    def _event_subscribers(self, rows: Iterable[dict]) -> None:
        for row in rows:
            if self.done("event_subscribers", row["id"]):
                continue
            sub, _created = EventSubscriber.objects.get_or_create(email=row["email"].strip().lower())
            self.remember("event_subscribers", row["id"], sub)

    def _feedback(self, rows: Iterable[dict]) -> None:
        for row in rows:
            if self.done("feedback", row["id"]):
                continue
            author = self.user_id(row["recipient_id"])
            if author is None:
                self.result.skip("feedback", f"feedback {row['id']}: author not moved")
                continue
            feedback = Feedback.objects.create(
                author_id=author,
                request_id=self.map["food_requests"].get(row.get("request_id") or 0),
                rating=row.get("rating"),
                comment=row["comment"][:3000],
                image=self.photo(row.get("image_path"), 1600) or "",
                admin_reply=row.get("admin_reply") or "",
                status=row.get("feedback_status") or Feedback.Status.OPEN,
            )
            self.keep_times(feedback, created_at=row.get("created_at"))
            self.remember("feedback", row["id"], feedback)
