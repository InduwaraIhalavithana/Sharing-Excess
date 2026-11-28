# Architecture decision records

Short records of why the big choices were made. Copy `0000-template.md` for a new one.

| # | Decision | Status |
|---|---|---|
| [0001](0001-django-over-fastapi.md) | Use Django instead of FastAPI | Accepted |
| [0002](0002-postgresql-postgis.md) | PostgreSQL + PostGIS (SQL, not NoSQL) | Accepted |
| [0003](0003-server-rendered-htmx.md) | Server-rendered pages with HTMX instead of a SPA | Accepted |
| [0004](0004-celery-redis.md) | Celery + Redis for background work | Accepted |
| [0005](0005-channels-htmx-websockets.md) | Django Channels + HTMX WebSockets for live updates | Accepted |
| [0006](0006-sessions-allauth.md) | Sessions + django-allauth for accounts (buy, not build) | Accepted |
| [0007](0007-modular-monolith.md) | Modular monolith with layered apps | Accepted |
| [0008](0008-web-push-vapid.md) | Web Push with VAPID keys, no Firebase | Accepted |
| [0009](0009-website-only.md) | Website only for now; mobile later through the API | Accepted |
