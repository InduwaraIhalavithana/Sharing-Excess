# ADR 0004: Celery + Redis for background work

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
Emails, alert fan-out, image processing, expiry sweeps and nightly rollups must not slow down page requests. v2 ran an in-process loop.

## Decision
Use **Celery 5.7** with **Redis** as broker and **django-celery-beat** for schedules (editable in the admin).

## Alternatives considered
- **ARQ**: async-first, used in ConferenceHub; weaker Django integration.
- **Django's built-in tasks framework**: new, with limited backends.
- **Cron + management commands**: no retries, no visibility.

## Consequences
- Retries with backoff, schedules visible in the admin, work runs in separate containers.
- Two more processes (worker, beat) to run and monitor.
