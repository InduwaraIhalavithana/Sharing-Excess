# Sharing Excess

[![CI](https://github.com/InduwaraIhalavithana/Sharing-Excess/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/InduwaraIhalavithana/Sharing-Excess/actions/workflows/ci.yml?query=branch%3Amaster) [![Quality gate](https://sonarcloud.io/api/project_badges/measure?project=InduwaraIhalavithana_Sharing-Excess&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=InduwaraIhalavithana_Sharing-Excess) [![Coverage](https://sonarcloud.io/api/project_badges/measure?project=InduwaraIhalavithana_Sharing-Excess&metric=coverage)](https://sonarcloud.io/summary/new_code?id=InduwaraIhalavithana_Sharing-Excess) [![Security](https://sonarcloud.io/api/project_badges/measure?project=InduwaraIhalavithana_Sharing-Excess&metric=security_rating)](https://sonarcloud.io/summary/new_code?id=InduwaraIhalavithana_Sharing-Excess)

**Fighting world hunger and poverty, one district at a time.** Sharing Excess is a website where people in Sri Lanka
give food and everyday essentials (clothes, school supplies, household items, baby and hygiene items) to the people who
need them most, nearby and free. No money changes hands.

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
- **Everyone can use it**: English, Sinhala and Tamil; light and dark themes; phones to wide screens and Windows
  scaling up to 150 %; installable as an app; a low-data mode; WCAG 2.2 AA checked by axe on every page.
- **Your data is yours**: download everything as a file, withdraw consents, or delete your account; old data is
  removed on a schedule ([privacy and security](docs/security.md)).

## Tech stack

| Layer | Technology |
|---|---|
| Web | Django 6, server-rendered templates, HTMX, Alpine.js (CSP build), Tailwind CSS v4, Lucide icons |
| Data | PostgreSQL 18 + PostGIS, Redis |
| Background | Celery (worker + beat), Django Channels (WebSockets), Web Push |
| Accounts | django-allauth (email codes, two-step sign-in), Argon2 passwords |
| Quality | pytest (unit, property-based, race), Playwright + axe, Lighthouse CI, k6, Ruff, mypy, import-linter |
| Security | strict CSP, CodeQL, ZAP baseline, pip-audit, SonarCloud |
| Delivery | Docker Compose, gunicorn + uvicorn behind nginx, GitHub Actions |

Why these choices: [architecture decisions](docs/adr/README.md).

## Run it on Windows

Needs [Docker Desktop](https://www.docker.com/products/docker-desktop/) and nothing else.

1. Double-click **`setup.bat`** once. It creates `.env` with random secrets, asks for the admin email and password
   (kept only in your local `.env`), builds the app and fills the database.
2. Double-click **`start-services.bat`**. The site opens at <http://localhost:8004>; emails go to a local inbox at
   <http://localhost:8026>.
3. Double-click **`stop-services.bat`** to stop. Your data is kept.

Ports: site 8004, PostGIS 5433, Redis 6380, mail inbox 8026.

```bash
docker compose exec web python manage.py seed_demo      # demo donors, NGOs, food, essentials and events
docker compose exec web python -m pytest tests/unit     # unit tests (real PostGIS)
docker compose --profile e2e run --rm e2e               # browser tests (Playwright + axe)
docker compose exec web python manage.py import_v2 --help   # move data from the old v2 app
```

## Documentation

| | |
|---|---|
| [docs/](docs/README.md) | Everything below, as a site (`mkdocs serve`) |
| [Requirements](docs/requirements.md) | Purpose, users, user stories, scope |
| [Rules](docs/rules.md) | Every business rule and the test that proves it |
| [Diagrams](docs/diagrams.md) | Context, containers, data model, request states |
| [Quality](docs/quality.md) | Accessibility, Lighthouse and load-test results |
| [Security](docs/security.md) | Privacy rights, retention, security checks |
| [Moving from v2](docs/import-v2.md) | Importing the old app's accounts and records |
| [Changelog](CHANGELOG.md) | What changed, release by release |

v3 is a rebuild. The previous version (FastAPI + React) is kept at the [`v2-final`](../../tree/v2-final) tag.

## Author

Designed and built by **Induwara Ihalavithana** in Sri Lanka.
[More projects](https://induwara-ihalavithana.vercel.app).

## Licence

[MIT](LICENSE). Icons: [Lucide](https://lucide.dev) (ISC).
