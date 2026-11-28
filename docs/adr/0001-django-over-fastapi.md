# ADR 0001: Use Django instead of FastAPI

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
v2 is FastAPI + SQLAlchemy + Alembic with a custom React admin. v3 is a website only, needs an admin panel, forms, sessions, i18n and geospatial queries, and should broaden the owner's skills beyond FastAPI (used in SmartAgri and ConferenceHub).

## Decision
Build v3 on **Django** (6.0.x) with its ORM, migrations, forms, sessions, admin and gettext i18n, plus GeoDjango.

## Alternatives considered
- **Keep FastAPI**: would need a hand-built admin, forms, sessions and template i18n again; repeats existing skills.
- **Flask**: smaller ecosystem for admin, auth and geo; more assembly.

## Consequences
- Much less custom code (admin, auth, forms); a widely hired skill.
- Async is partial in Django; real-time goes through Channels (ADR 0005) and heavy work through Celery (ADR 0004).
- v2 code cannot be reused directly; its rules are re-implemented with tests.
