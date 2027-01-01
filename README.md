# Sharing Excess

[![CI](https://github.com/InduwaraIhalavithana/Sharing-Excess/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/InduwaraIhalavithana/Sharing-Excess/actions/workflows/ci.yml?query=branch%3Amain) [![Quality gate](https://sonarcloud.io/api/project_badges/measure?project=InduwaraIhalavithana_Sharing-Excess&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=InduwaraIhalavithana_Sharing-Excess) [![Coverage](https://sonarcloud.io/api/project_badges/measure?project=InduwaraIhalavithana_Sharing-Excess&metric=coverage)](https://sonarcloud.io/summary/new_code?id=InduwaraIhalavithana_Sharing-Excess) [![Security](https://sonarcloud.io/api/project_badges/measure?project=InduwaraIhalavithana_Sharing-Excess&metric=security_rating)](https://sonarcloud.io/summary/new_code?id=InduwaraIhalavithana_Sharing-Excess)

A website where people in Sri Lanka give food and everyday essentials (clothes, school supplies, household, baby and hygiene items) to people nearby, free. No money changes hands.

**[Demo video](https://lnkd.in/p/gKSmPbYW)** · **[Documentation](docs/README.md)** · **[Changelog](CHANGELOG.md)**

![Sharing Excess home page](docs/screenshots/01-home.jpg)

## How it works

1. **Post it.** A home, hotel, shop or temple adds a photo, the amount and until when.
2. **Ask for it.** Their own district sees it first, then the neighbouring ones. Asking holds the amount at once.
3. **Pass it on.** The donor accepts or declines. Only after a yes do both see phone numbers and the pickup address. Afterwards they rate each other.

Approved NGOs request food and run community events. One admin approves NGOs and handles reports.

## Features

- **Nearest first:** by district and neighbours (PostGIS), or by distance
- **Cannot be oversold:** a row lock holds each request's amount, with a database constraint behind it
- **Live:** stock, requests and notifications over WebSockets, plus browser and e-mail alerts
- **For everyone:** English, සිංහල and தமிழ், light and dark, phone to wide screen, installable, low-data mode, WCAG 2.2 AA checked with axe
- **Your data:** download it, withdraw consents or delete your account ([privacy and security](docs/security.md))

## Screenshots

| | |
|---|---|
| ![Find food and essentials](docs/screenshots/05-find.jpg) | ![District map with counts](docs/screenshots/03-map.jpg) |
| ![Donor dashboard](docs/screenshots/07-donor-dashboard.jpg) | ![Home in dark mode](docs/screenshots/02-home-dark.jpg) |

Demo data, not real people.

## Tech

| Layer | Technology |
|---|---|
| Web | Django 6, server-rendered templates, HTMX, Alpine.js (CSP build), Tailwind CSS v4, Lucide icons |
| Data | PostgreSQL 18 with PostGIS, Redis |
| Live and background | Django Channels (WebSockets), Celery, Web Push |
| Accounts | django-allauth, Argon2 |
| Quality | pytest, Playwright with axe, Lighthouse CI, k6, Ruff, mypy, import-linter, SonarCloud |
| Security | Strict CSP, CodeQL, ZAP baseline, pip-audit |
| Delivery | Docker Compose, nginx, gunicorn and uvicorn, GitHub Actions |

Why these choices: [architecture decisions](docs/adr/README.md).

## Quality

- **887 tests** on every pull request: 698 unit (96% coverage, gate 85%) and 189 in a browser with axe
- **Lighthouse:** accessibility, best practices and SEO 100; performance 87 to 99
- **Load:** 50 people asking for the same 10 portions get exactly 10. The signed-in race is over its 800 ms target on a shared laptop ([why](docs/quality.md))

Not hosted: it runs on your own computer. Going live would still need backups, alerts and HSTS.

## Run it (Windows)

Needs only [Docker Desktop](https://www.docker.com/products/docker-desktop/).

1. Run **`setup.bat`** once: it makes `.env` with random secrets, asks for the admin e-mail and password, builds and fills the database.
2. Run **`start-services.bat`**. Site: <http://localhost:8200>, local mail inbox: <http://localhost:8203>.
3. Stop with **`stop-services.bat`**. Data is kept.

```bash
docker compose exec web python manage.py seed_demo      # demo data
docker compose exec web python -m pytest tests/unit     # unit tests
docker compose --profile e2e run --rm e2e               # browser tests
```

<details>
<summary>A second copy (another checkout or worktree)</summary>

The project name `sharing-excess-v3` is fixed, so a second folder would share the same containers and database; the launchers refuse to run there. Give the copy its own name, ports and `.env`, and always pass the name:

```powershell
docker compose -p my-copy -f compose.yaml -f my-ports.yaml up -d --build web worker beat css
```

`my-ports.yaml` replaces each service's `ports:` with `!override`. Open the copy as `127.0.0.1:<port>` so it does not clear the real site's cookies.

</details>

<details>
<summary>Back up and restore</summary>

The database and photos live in Docker volumes. With the site running, in PowerShell from the project folder (`backups\` is never committed):

```powershell
mkdir backups\today
docker compose exec db pg_dump -U sharing -d sharing_excess -Fc -f /tmp/site.dump
docker compose cp db:/tmp/site.dump backups\today\database.dump
docker compose cp web:/app/media backups\today\media
```

Also keep a private copy of `.env` (secret and push keys). A backup holds personal data: guard it and delete old copies.

**Restore** replaces everything in the database. On a new PC, run `setup.bat` and `start-services.bat` first.

```powershell
docker compose stop web worker beat
docker compose cp backups\today\database.dump db:/tmp/site.dump
docker compose exec db dropdb -U sharing --force sharing_excess
docker compose exec db createdb -U sharing -T template0 sharing_excess
docker compose exec db pg_restore -U sharing -d sharing_excess --exit-on-error /tmp/site.dump
docker compose up -d --wait web worker beat
docker compose cp backups\today\media/. web:/app/media
```

Do not send a dump through PowerShell's `>`: it damages the file.

</details>

## Author and licence

Designed and built by **Induwara Ihalavithana** in Sri Lanka ([more projects](https://induwara-ihalavithana.vercel.app)).

Copyright (c) 2026 Induwara Ihalavithana. All rights reserved. Icons: [Lucide](https://lucide.dev) (ISC).
