# Moving from v2

`manage.py import_v2` copies the old app's data (FastAPI + PostgreSQL) into v3. People keep their
accounts and passwords; nobody signs up again.

## What moves

| v2 | v3 |
|---|---|
| Users (donors, recipients, NGOs) | Accounts with the same email, name, role, district, phone and join date |
| Passwords (passlib PBKDF2-SHA256) | Kept as they are; switched to Argon2 the first time the person signs in |
| "Pending" users (code never entered) | Asked to confirm their email on first sign-in |
| Suspended users | Suspended |
| Profile photos and NGO logos | Re-encoded as WebP without location data |
| NGO name, description, approval | NGO profile |
| Alert districts and food types | Alert choices |
| Listings and their photos | Listings (the district's centre as the map point; v2 kept no position) |
| Requests, ratings, reports, events (with photos), sign-ups, event subscribers, feedback | Same records. Event subscribers arrive unconfirmed: they get no event emails until they subscribe again and confirm, and are removed after 7 days |

What does **not** move:

- **v2 admin accounts.** v3 has one admin, made by `manage.py create_admin` from `.env`; nothing of the old admin's
  password comes across.
- **Notifications** (short-lived messages about things that already happened), sign-up codes, and v2's free-text
  "location" line (v3 asks for a district).

## How to run it

1. Back up both databases first.
2. Restore a `pg_dump` of v2 into a scratch database next to v3's, and copy v2's `backend/uploads/` folder where the
   `web` container can read it.
3. Dry run (nothing is saved, photos are checked but not written):

   ```bash
   docker compose exec web python manage.py import_v2 --source postgresql://USER:PASS@db:5432/v2_copy --uploads /tmp/v2-uploads
   ```

4. Read the summary (added and skipped per table, with a reason for each skip), then run again with `--commit`.
5. Drop the scratch database and the copied uploads.

The import refuses to write when `DEBUG` is off unless `--production` is also given. Running it again only adds what is
new: every moved row is remembered in `core.ImportedRecord`. An account whose email already exists in v3 is linked,
never changed.

## Done on 2026-11-30

v2 held 2 accounts and no listings. The donor account came across with its photo, district and original join date. The
v2 admin was skipped by the import as designed; because v3 had no admin yet, it was then copied by hand at the owner's
request, keeping its v2 password hash (never shown). Backups: `Sharing Excess/backups/sharing_excess_2026-11-30_before-v3-import.dump`
(v2) and `backups/v3-dev_2026-11-30_before-v2-import.dump` (v3 dev).
