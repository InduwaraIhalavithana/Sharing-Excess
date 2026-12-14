# Security and privacy

How Sharing Excess protects people's data, and what is checked automatically. The rules and their tests are in
[rules.md](rules.md) (P1-P5, S1-S7).

## Personal data (Sri Lanka PDPA)

| Right | Where | Notes |
|---|---|---|
| Consent | Settings → Privacy and your data | Email alerts, browser notifications, location. Every change is a new dated row (`privacy.Consent`), so the history is kept. Withdrawing takes effect at once. |
| Access and portability | same page → Prepare my data | Needs a fresh sign-in. A Celery job writes one JSON file to `PRIVATE_ROOT/exports/` (outside `MEDIA_ROOT`, never served by nginx). The download link works only for the owner, for 48 hours. One new file an hour. |
| Correction | Settings | Name, phone, district, photo, language. |
| Erasure | same page → Delete my account | Needs a fresh sign-in and the email typed. Open handovers end first. Personal fields, photos, messages, feedback, notifications, consents, push subscriptions, event contact details and photos, event-email subscriptions for verified addresses and sessions are deleted; the user row stays as an inactive "Deleted member" so ratings and reports keep their history. The admin account is refused. Logged as `user.erase`. |

Retention runs nightly at 04:00 (`apps.privacy.tasks.apply_retention`):

| Data | Kept |
|---|---|
| Pickup address and phone on a listing | 30 days after the last handover or the end of the listing |
| Listing photos | 90 days after the listing expires or is closed |
| Notifications | 180 days |
| Data export files | 48 hours |
| Contact-page messages | 1 year |
| Event-email address that was never confirmed | 7 days |
| Admin action log | 2 years |

## Rate limits

Sign-in, sign-up and password reset are limited by allauth (`ACCOUNT_RATE_LIMITS`); contact, reports, event
subscriptions and food requests by `apps/core/ratelimit.py`. Both find the visitor's address the same way. In
production nginx adds it as the last `X-Forwarded-For` entry and `ALLAUTH_TRUSTED_PROXY_COUNT = 1` trusts only that
entry. In development the header is ignored. **If a CDN or a second proxy is put in front of nginx, raise the count**,
or every visitor will share one limit again.

## Automatic checks in CI

- **Image contents** (`scripts/check_image_contents.py`): the production image holds no `.env`, database dump, upload,
  data export, `.git` or `.venv`.
- **Separate rate limits** (`scripts/check_visitor_limits.py`): against the production build behind nginx, one visitor
  using up a limit does not block a second, and cannot get past it by forging headers.
- **OWASP ZAP baseline** against the running Docker stack. `scripts/zap_gate.py` fails the build on any High alert
  and on any Medium alert except the accepted one below. The report is kept as the `zap-report` artifact.
- **pip-audit** on the locked dependencies.
- **CodeQL** (Python and JavaScript, security-extended queries) on every pull request and weekly.
- **Dependabot** weekly for Python packages, Docker images and actions, waiting 7 days after each release.
  Dependabot reads its settings from the default branch, so it starts once v3 is merged into `main`.
- **SonarCloud** (free plan, set up 2026-11-29) runs in the unit-test job using the `SONAR_TOKEN` secret, with coverage.
  Automatic Analysis is off. The free plan shows only the main branch, so SonarCloud's main branch is set to `v3`;
  rename it back to `main` when v3 is merged (Administration → Branches and Pull Requests).
  Marked `# NOSONAR` on purpose: the v2 password hasher (standard PBKDF2-SHA256, only to verify imported hashes,
  upgraded to Argon2 at sign-in), allauth rate-limit names that contain "password", and the local test database URL.

## Accepted findings

| Finding | Why it is accepted |
|---|---|
| ZAP 10055, CSP allows inline and eval scripts, `/admin/` only | The admin panel (Unfold) uses inline styles and the standard Alpine build. Only signed-in staff can open it. The public site has a strict CSP with nonces. |
| ZAP 10021 / 10063, headers missing on `/static/` files (dev only) | In development Django's static handler skips middleware. In production nginx serves static files and adds `nosniff` and CORP (`deploy/nginx/nginx.conf`). |
| ZAP 90004, no Cross-Origin-Embedder-Policy | Map tiles come from OpenStreetMap, which does not send the headers that `require-corp` needs. |
| ZAP 10110, `eval` in `htmx.min.js` | HTMX's optional `hx-on`/`js:` features; the CSP blocks eval on the public site. |

## Reporting a problem

See `/.well-known/security.txt` on the live site, or write to the admin from the contact page.
