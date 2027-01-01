# Sharing Excess

[![CI](https://github.com/InduwaraIhalavithana/Sharing-Excess/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/InduwaraIhalavithana/Sharing-Excess/actions/workflows/ci.yml?query=branch%3Amain) [![Quality gate](https://sonarcloud.io/api/project_badges/measure?project=InduwaraIhalavithana_Sharing-Excess&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=InduwaraIhalavithana_Sharing-Excess) [![Coverage](https://sonarcloud.io/api/project_badges/measure?project=InduwaraIhalavithana_Sharing-Excess&metric=coverage)](https://sonarcloud.io/summary/new_code?id=InduwaraIhalavithana_Sharing-Excess) [![Security](https://sonarcloud.io/api/project_badges/measure?project=InduwaraIhalavithana_Sharing-Excess&metric=security_rating)](https://sonarcloud.io/summary/new_code?id=InduwaraIhalavithana_Sharing-Excess)

**Fighting world hunger and poverty, one district at a time.** Sharing Excess is a website where people in Sri Lanka
give food and everyday essentials (clothes, school supplies, household items, baby and hygiene items) to the people who
need them most, nearby and free. No money changes hands.

**Demo video:** [watch the walkthrough on LinkedIn](https://lnkd.in/p/gKSmPbYW)

![Sharing Excess home page](docs/screenshots/01-home.jpg)

## How it works

1. **Post it.** A donor (a home, hotel, shop or temple) adds a photo, how much there is and until when. It goes live at
   once.
2. **Ask for it.** People nearby see it first: their own district, then the districts next door. Asking holds the amount
   for them straight away, so nobody is promised the same thing twice.
3. **Pass it on.** The donor accepts or declines (with a reason). Only after a yes do the two see each other's phone
   number and the pickup address. After the handover they rate each other.

Approved NGOs ask for food for the people they serve and run community events (food drives, distributions, volunteer
days). One admin approves NGOs and handles reports.

## Screenshots

| | |
|---|---|
| ![Home in dark mode](docs/screenshots/02-home-dark.jpg) | ![District map with counts](docs/screenshots/03-map.jpg) |
| **Dark mode** ("golden night") | **Across the island**: a count on each district with things on offer |
| ![Find page](docs/screenshots/05-find.jpg) | ![Essentials](docs/screenshots/06-essentials.jpg) |
| **Find**: nearest first, filters, live "Just shared" | **Essentials**: clothes, school supplies, household, baby |
| ![Donor dashboard](docs/screenshots/07-donor-dashboard.jpg) | ![Recipient dashboard](docs/screenshots/08-recipient-dashboard.jpg) |
| **Donor**: requests waiting, accept or decline | **Recipient**: requests and food near you |
| ![About and the creator](docs/screenshots/11-about.jpg) | ![Sinhala](docs/screenshots/12-sinhala.jpg) |
| **About** | **සිංහල** and **தமிழ்** throughout |

<p><img src="docs/screenshots/13-phone.jpg" alt="Phone layout" width="260"> <img src="docs/screenshots/14-phone-find-dark.jpg" alt="Find on a phone, in Tamil, dark mode" width="260"></p>

The screenshots show demo data (`manage.py seed_demo`), not real people.

## What it does

- **Nearest first**: own district, then neighbours (a PostGIS border table), or by distance with "Use my location".
- **Stock that cannot be oversold**: a request holds its amount under a row lock; declines, cancellations, no-shows and
  expiry give it back. A database check constraint is the last line of defence.
- **Private until yes**: exact addresses and phone numbers are shown only to the two people in an accepted request.
- **Live**: stock, new requests and notifications update without reloading (WebSockets); browser notifications and
  emails for alerts in your districts and categories.
- **Everyone can use it**: English, Sinhala and Tamil; light and dark themes; phones to wide screens (checked from 390 to
  1920 px, which covers Windows scaling of 125 % and 150 %); installable as an app; a low-data mode; WCAG 2.2 AA checked by axe on every page.
- **Your data is yours**: download everything as a file, withdraw consents, or delete your account; old data is
  removed on a schedule ([privacy and security](docs/security.md)).

## Status

Finished and not hosted: it runs on your own computer with Docker. It was reviewed in three audits and every finding
that mattered is fixed and merged (PR 101 to 105 for the last one).

- 698 unit tests (96 % coverage, gate 85 %) and 189 browser tests with axe checks, run in CI on every pull request.
- Lighthouse on a production build: accessibility, best practices and SEO 100; performance 87 to 99.
- Load test with 200 browsers and 50 people asking for the same 10 portions: exactly 10 go out, none are oversold. The
  signed-in race is slower than its 800 ms target on a shared laptop; why that is accepted is in
  [Quality](docs/quality.md).
- Going live would still need backups, alerts and HSTS (not done on purpose).

## Tech stack

| Layer | Technology |
|---|---|
| Web | Django 6, server-rendered templates, HTMX, Alpine.js (CSP build), Tailwind CSS v4, Lucide icons |
| Data | PostgreSQL 18 + PostGIS, Redis |
| Background | Celery (worker + beat), Django Channels (WebSockets), Web Push |
| Accounts | django-allauth (email and password), Argon2 passwords |
| Quality | pytest (unit, property-based, race), Playwright + axe, Lighthouse CI, k6, Ruff, mypy, import-linter |
| Security | strict CSP, CodeQL, ZAP baseline, pip-audit, SonarCloud |
| Delivery | Docker Compose, gunicorn + uvicorn behind nginx, GitHub Actions |

Why these choices: [architecture decisions](docs/adr/README.md).

## Run it on Windows

Needs [Docker Desktop](https://www.docker.com/products/docker-desktop/) and nothing else.

1. Double-click **`setup.bat`** once. It creates `.env` with random secrets, asks for the admin email and password
   (kept only in your local `.env`), builds the app and fills the database.
2. Double-click **`start-services.bat`**. The site opens at <http://localhost:8200>; emails go to a local inbox at
   <http://localhost:8203>.
3. Double-click **`stop-services.bat`** to stop. Your data is kept.

Ports: site 8200, PostGIS 8201, Redis 8202, mail inbox 8203.

```bash
docker compose exec web python manage.py seed_demo      # demo donors, NGOs, food, essentials and events
docker compose exec web python -m pytest tests/unit     # unit tests (real PostGIS)
docker compose --profile e2e run --rm e2e               # browser tests (Playwright + axe)
```

## A second copy (another checkout or worktree)

`compose.yaml` fixes the project name `sharing-excess-v3`, so a second folder would share the first one's containers
and database volume. The three launchers therefore refuse to run in a folder that is not the one that owns the
project (`scripts/check-project-folder.ps1`). To run a copy on purpose, give it its own name and ports and always pass
the name to compose:

```powershell
docker compose -p my-copy -f compose.yaml -f my-ports.yaml up -d --build web worker beat css
```

`my-ports.yaml` replaces the `ports:` of each service with `!override` (see the throwaway stacks in the audit notes),
and the copy gets its own `.env`. Open it as `127.0.0.1:<port>`, not `localhost`, so it cannot clear the real site's cookies.

## Back up and restore

The database and the uploaded photos live in Docker volumes, not in this folder. Start the site, then run these in
PowerShell from the project folder. `backups\today` can be any new folder; `backups\` is never committed.

```powershell
mkdir backups\today
docker compose exec db pg_dump -U sharing -d sharing_excess -Fc -f /tmp/site.dump
docker compose cp db:/tmp/site.dump backups\today\database.dump
docker compose cp web:/app/media backups\today\media
```

Keep a copy of `.env` somewhere private too: it holds the secret key and the push keys. The backup holds people's
personal data, so treat it like the database itself and delete old copies.

**Restore.** This replaces everything in the database with the backup. On a new PC, run `setup.bat` and
`start-services.bat` first.

```powershell
docker compose stop web worker beat
docker compose cp backups\today\database.dump db:/tmp/site.dump
docker compose exec db dropdb -U sharing --force sharing_excess
docker compose exec db createdb -U sharing -T template0 sharing_excess
docker compose exec db pg_restore -U sharing -d sharing_excess --exit-on-error /tmp/site.dump
docker compose up -d --wait web worker beat
docker compose cp backups\today\media/. web:/app/media
```

Do not send a dump through PowerShell's `>`: it damages the file, which is why the commands write inside the container
and copy the file out.

## Documentation

| | |
|---|---|
| [docs/](docs/README.md) | Everything below, as a site (`mkdocs serve`) |
| [Requirements](docs/requirements.md) | Purpose, users, user stories, scope |
| [Rules](docs/rules.md) | Every business rule and the test that proves it |
| [Diagrams](docs/diagrams.md) | Context, containers, data model, request states |
| [Quality](docs/quality.md) | Accessibility, Lighthouse and load-test results |
| [Security](docs/security.md) | Privacy rights, retention, security checks |
| [Changelog](CHANGELOG.md) | What changed, release by release |

v3 is a rebuild. It replaced an earlier version built with FastAPI and React (v2, no longer in the repository).

## Author

Designed and built by **Induwara Ihalavithana** in Sri Lanka.
[More projects](https://induwara-ihalavithana.vercel.app).

## Licence

Copyright (c) 2026 Induwara Ihalavithana. All rights reserved. Icons: [Lucide](https://lucide.dev) (ISC).
