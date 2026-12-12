# ADR 0006: Sessions + django-allauth for accounts (buy, not build)

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
v2 used JWTs in browser storage and hand-written OTP, reset and verification flows. v3 is server-rendered.

## Decision
Use **Django sessions** (Secure, HttpOnly, SameSite=Lax) with **django-allauth** for sign-up, email codes, login by code, and password reset. There is no
two-factor step (removed on 2026-12-12, owner decision). Passwords use Argon2; v2's passlib `$pbkdf2-sha256$` hashes are verified by a small custom hasher and upgraded at the next sign-in. Token auth only for the small public API.

## Alternatives considered
- **Build again (JWT + custom OTP)**: more code and more security risk, no gain for a website.
- **Hosted auth (Auth0, Clerk, Firebase Auth)**: vendor lock-in, cost, data outside the project.

## Consequences
- Session cookies cannot be read by page scripts; CSRF protection covers forms and HTMX requests.
- allauth templates are restyled to the new design and translated.
