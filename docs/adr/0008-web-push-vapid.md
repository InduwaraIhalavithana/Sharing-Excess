# ADR 0008: Web Push with VAPID keys, no Firebase

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
With no mobile app, push notifications go to browsers and installed PWAs.

## Decision
Use the standard **Web Push** protocol with VAPID keys (`pywebpush`), subscriptions stored per browser, sent by Celery.

## Alternatives considered
- **Firebase Cloud Messaging**: needs a Google project and SDK; unnecessary for browsers.
- **No push**: people would miss time-sensitive food.

## Consequences
- No third-party account; keys live in environment variables.
- On iPhone, push works only when the site is installed to the home screen; email and in-app notifications remain the baseline.
