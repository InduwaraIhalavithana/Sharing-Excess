# Changelog

All notable changes to Sharing Excess v3. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed (dependency and bug check, 2026-12-22)

- Deleting an account now removes the name from other people's notifications even after a title or name change, and
  from the two-hour "waiting for your answer" reminder. Reasons typed for declining or cancelling are removed too.
- Suspending an account gives back the food it had asked for and nobody had answered; a donor cannot accept a
  suspended person.
- People who joined an event are told of a new time or place and are reminded again. A finished event's date can no
  longer be changed.
- An accepted recipient is told of a new pickup address or time, and gets a new pickup reminder for a later time.
- When the admin deletes a listing or an event, the people who had asked or joined are told.
- `setup.bat` saves the admin password exactly as typed (`$`, `#`, quotes and non-English letters were changed). A
  single quote, or a backslash at the end, is refused with a message.
- Photo uploads accept JPEG, PNG and WebP only; a NUL byte in push keys is refused; one unreachable browser no longer
  stops notifications to the others.
- The weekly email counts completed handovers, so bread, milk and grams are no longer shown as "0 meals and 0 kg".

### Changed (dependencies)

- nginx 1.31 (1.29 is end of life), CodeQL Action v4, sentry-sdk 3.1.0, ruff 0.17.7, hypothesis 6.173.3.

### Changed (admin panel, PR 107)

- The admin can no longer create or edit accounts, set passwords, change roles or attach email addresses: users and
  email addresses are view-only. Suspend, restore, delete and NGO approval stay.

### Changed (final cleanup)

- README: a Status section, the broken link to the removed v2 import guide is gone, and the Windows scaling claim says
  what was checked (390 to 1920 px).

### Documented (audit 3 phase 6)

- `docs/quality.md`: the 800 ms signed-in race target is recorded as not meaningful for a same-millisecond burst on a
  shared 6-CPU machine (nothing oversold, no failures); Lighthouse re-measured after the look polish.

### Changed (audit 3 look polish)

- The side panel on the sign-in and sign-up pages is filled: sample rows with line icons, three "how it works" steps
  and a larger map, instead of a few lines at the top of a tall green block.
- Essentials use a deeper teal-green (`--essential`) instead of the blue (`--sky`): chips, tiles, the private box,
  the essentials picture backgrounds and the workshop event dates.
- On a phone the four home and about stat tiles sit two per row (they took about 360 px of height one per row).
- The keyboard focus ring on a card is two rings, a dark one and the yellow one, so it shows on any picture.
- The first screen of the home page moves in by position only: it is no longer invisible until a script runs.

### Removed (audit 3 cleanup)

- The v2 importer (`manage.py import_v2`, `core.ImportedRecord` and its table), its guide, and the clickable
  mock-ups in `docs/design/refresh/` with the development-only `/design/` page. The password hasher for imported v2
  accounts stays, so people who never signed in since the move can still sign in.
- The unused `django-cotton` package.

### Changed (speed)

- Home and Find food no longer read every live listing to show the five newest ("just shared"): a database index makes
  that query 300 times faster at 20,000 listings (22.5 ms to 0.07 ms), and both pages answer about 4 times faster
  under the k6 load test.

### Fixed (upkeep)

- Dependabot version updates run again: they were still aimed at a branch that no longer exists.
- In the local production-style setup (`prodlike`), photo uploads work, emails are sent and data downloads are
  produced: it now has its own background worker and scheduler, and its folders belong to the user it runs as.
- The unit tests no longer change with the values in `.env`.
- The README explains how to back up and restore the database and photos.

### Changed (phones and confirmations)

- Closing a listing, cancelling an event or a request, marking "They did not come" and deleting a notification now ask
  first: the button opens a small box with a second button. It works without JavaScript, and the server changes nothing
  without it.
- On phones and tablets (below 1100 px), the find-food filters fold behind a "Filters" button (the search box stays).
- On a phone, sign-up, sign-in and the other account pages show the form before the decorative panel.
- A page your kind of account cannot open now looks like the site, in all three languages.
- The "+" in the phone tab bar is named for where it goes, and one of a unit reads "1 pack", not "1 packs" (English and
  Tamil).
- Admin search boxes and date fields are named for screen readers, and small links and boxes are larger on phones.

### Changed (admin panel)

- The admin panel has the site's look: logo, green sidebar, a dashboard showing what needs attention, coloured
  status labels, category chips on food listings, and light and dark themes that follow the site's choice.
- The whole admin panel is in English, Sinhala and Tamil, with a language switch in the header.
- Approve and Reject buttons on a waiting organisation's page.
- Dates in the panel read day/month/year (public pages keep their own formats).
- Raw internals are no longer shown (map coordinates, "ngo.approved" codes), and the unused Groups page is gone.
- Changing the language or theme keeps what you typed but have not saved.

### Changed (event emails)

- Event emails start only after the address is confirmed: subscribing sends a link (in the page's language, valid 7
  days) and the page it opens has a Confirm button. Addresses subscribed or imported before this count as
  unconfirmed; unconfirmed addresses are removed after 7 days. Unsubscribe links already sent keep working.

### Fixed

- Deleting an account also clears the contact details and photos of its events, and stops event emails to its
  verified addresses.
- A recipient's public profile shows other people only the first name, role, date joined and rating score. The
  recipient, the admin and a donor they have asked for food see all of it. The privacy page says so.
- Browser push accepts only the push services of known browsers, both when a browser subscribes and when a message
  is sent. A refused browser is told, instead of looking switched on.
- Opening a find link with a location in it no longer records location consent; pressing "Use my location" does.
- The production image no longer copies `.env`, database dumps, uploads or `.git` into itself (`.dockerignore`).
  CI plants fake ones, builds the image and fails if any of them is inside.
- Behind nginx every visitor now has their own rate limits (sign-in, contact, reports, event subscriptions). Before,
  all visitors shared one, so anyone could use it up for everybody.
- The browser tab shows the SE dragon (it showed the React logo).
- "Sign in" in the header now leads to the dashboard, not back to the page it was clicked on.

### Removed

- "Send me a sign-in code": sign-in is by email and password. A forgotten password is reset by email.
- The "Install the app" button in the footer. There is no separate app; browsers can still install the site
  from their own menu.

### Removed (two-step sign-in)

- Authenticator-app two-step sign-in is gone, for the admin and for members. Signing in with a password is
  unchanged. Run `python manage.py migrate mfa zero` once, before updating, to drop its empty table.

### Changed (local ports)

- On this computer the site is now on 8200, PostGIS on 8201, Redis on 8202, the mail inbox on 8203, mail sending on
  8204 and the production-like test on 8205, so all local projects can run side by side.

### Added (help and tours)

- A Help button on every page: a short tour of that page, the Help and support page, feedback and contact.
- A Help and support page in English, Sinhala and Tamil: short answers and a link that starts each page's tour.

### Fixed (responsive)

- Width checks now measure with the real Sinhala and Tamil fonts (a first visit draws a narrower fallback). This showed
  the Tamil sign-in and password-reset pages sticking out on phones, and the home page at 360 px; both fixed.

### Changed (Phase 8: design refresh)

- New look, approved by the owner (mock-ups in `docs/design/refresh/`): the original SE + dragon logo; one colour
  family from the logo with a warm "sunlit harvest" light theme and a "golden night" dark theme; Lucide icons; a hero
  illustration of two hands passing on a basket; a coloured band and character for each page and role; a colourful
  district map with a count pin per district; scroll reveals and page transitions (off with reduced motion); a compact
  footer and a phone tab bar.
- The mission is now "fighting world hunger and poverty": food and essentials, free, no money involved. Wording about
  "surplus" and "waste" is gone.
- One page width for every page: Windows at 100-150 % scaling (1920 to 1280 CSS px) uses 90-95 % of the window.

### Added (Phase 8)

- Essentials: clothes, school supplies, household items, baby and hygiene, with the same request and handover flow,
  a Food / Essentials switch on the find page, and two new units (sets, bags).
- `manage.py import_v2`: moves v2 accounts (passwords keep working), photos and records into v3; dry run by default.
- The creator's photo and a short note on the About page; profile photos next to names across the site.
- A documentation site (MkDocs Material, `mkdocs.yml`), checked in CI and read locally with `mkdocs serve`; new README and screenshots
  (`tests/e2e/test_screenshots.py`, `manage.py demo_sessions`).
- Privacy notice and terms cover essentials.

### Added (Phase 7: quality)

- Installable app: web manifest, "Install the app" button, offline page in the visitor's language, cached CSS,
  scripts and icons (never pages, photos or personal data).
- Low-data mode (footer and Settings, per device): no list photos, photos on a tap, maps and web fonts only when asked.
- axe accessibility checks on every page in the browser tests; Lighthouse CI on the production build; k6 load test on
  a throwaway copy of the stack (`loadtests/`); review sheets for a native Sinhala and Tamil speaker
  (`scripts/translation_review.py`).
- Production setup: nginx (HTTPS, compression, long caching), gunicorn for pages and uvicorn for live updates.

### Changed (Phase 7)

- English pages no longer download the Sinhala and Tamil fonts; each language loads only its own script font.
  Sinhala and Tamil use the phone's font on a slow first load instead of shifting the page.
- Leaflet loads only when a map is drawn. Food cards are cached for 30 s and refreshed by every stock change.

### Fixed (Phase 7)

- Accessibility: home-map links hidden from screen readers, a low-contrast countdown, skipped heading levels, an
  invalid facts list.
- Translations: the build kept makemessages' guesses; the placeholder test now checks plural forms properly.

### Added (Phase 6: privacy and security)

- Settings → Privacy and your data: agree to or withdraw email alerts, browser notifications and the use of your
  location (kept as a dated history, applied at once); download everything held about you as a JSON file (ready
  within a minute, kept 48 hours, needs a fresh sign-in); delete your account (open handovers end first, ratings
  and reports stay anonymised as "Deleted member").
- Nightly retention job: contact details, photos, notifications, data files, contact messages and the admin log
  are removed on a schedule; the privacy notice lists the periods.
- Security: food requests rate-limited per person, login-code requests rate-limited, CSRF cookie hidden from
  scripts, at most 5 files per form, websockets limited to this host in the CSP, Cross-Origin-Resource-Policy,
  `/.well-known/security.txt`.
- CI: OWASP ZAP baseline (fails on High or unaccepted Medium), pip-audit, CodeQL, Dependabot (7-day cooldown) and
  SonarCloud (runs once a `SONAR_TOKEN` secret is added).
- SonarCloud findings fixed: read-only pages answer only GET/HEAD, theme and language cookies are secure on HTTPS,
  form help text is escaped, two unhandled promises in `app.js`. Badges for CI, quality gate, coverage and security.

### Added (Phase 5: background jobs and live updates)

- Celery worker and scheduler in the Docker stack (and the launchers). Every email, sign-up codes included, is
  sent in the background with retries, so a slow mail server never delays a page.
- Live updates over WebSockets (Channels + HTMX): the notification bell, a donor's waiting requests and the stock
  on a listing page change without reloading; pages still poll as a fallback.
- Food alerts for new listings by chosen districts, distance or food type, in-app and by email.
- Browser notifications (Web Push with VAPID keys, no Firebase); `setup.bat` creates the keys.
- Reminders: requests waiting two hours, food to collect within the hour, events an hour before and at the start.
- Weekly digest for donors; daily clean-up; nightly stock self-check; event emails to subscribers with unsubscribe.
- Event photos (up to three).
- Prometheus metrics at `/metrics` (token-protected) and optional OpenTelemetry traces.

### Fixed (Phase 5)

- Live connections timed out every 5 s with redis-py 8 (its new default socket timeout equals channels-redis's
  blocking read); the channel layer now uses a longer timeout.

### Added (Phase 4: signed-in areas)

- Dashboards for donors (requests waiting, refreshed every 30 s; handovers to finish; listings; meals and kilograms
  shared; rating), recipients and NGOs (open requests with progress, handovers to rate, food nearby, events).
- Post food with 1-3 photos (made smaller in the browser, re-encoded to WebP on the server with location data
  removed, plus thumbnails) and a pickup point tapped on a map; edit, add or remove photos, close.
- Request pages with a timeline, accept/decline, collected/handed over/no-show/cancel, call and directions links,
  and ratings.
- NGO events: create, edit, cancel, who is coming.
- Notifications page and header bell; report a listing, person, event or request from its page; feedback with
  the admin's reply; settings for profile, photo, language and food alert choices.
- Admin panel home with key numbers, work waiting and a 14-day chart.
- First-run tours per role; signing in now lands on the dashboard.

### Added (Phase 3: public website)

- Find food: search (works in Sinhala and Tamil), district or "use my location" (never stored), distance, food type
  and pickup/delivery filters that update only the results and keep the address in sync; list or map view
  (Leaflet + OpenStreetMap, ~1 km points only); more results load as you scroll.
- Listing page: photos, live stock, countdown and freshness band; request and cancel in place; guests sign in or
  sign up and come straight back to the same listing; contact details only after acceptance.
- Events (list, filters, details, join/leave, email subscription), NGO directory and profiles, public profiles with
  ratings, home page with live numbers and a district map, about, contact, privacy and terms, 404 and 500 pages.
- SEO: sitemap in three languages with hreflang, robots.txt, canonical and Open Graph tags, schema.org data.
- Phone menu; dates and countdowns in Sinhala and Tamil; `seed_demo` command for local demo data.

### Fixed (Phase 3)

- Tamil pages scrolled sideways at 1280 px (the footer credit could not wrap).
- Listings past their expiry time offered the request form until the expiry sweep ran.

### Added (Phase 2: core domain)

- Food listings with photos, private pickup details and a public map point snapped to a ~1 km grid.
- Nearest-first feed: by distance when a location is shared, otherwise own district, neighbouring districts, then the rest.
- Food requests as an explicit state machine; stock held through one facade under row locks and a database CHECK
  constraint; idempotency keys so a double-click or retry never makes two requests.
- Ratings, reports, community events (places, sign-ups, email subscribers), feedback with admin replies.
- NGO approval and rejection with a reason; account suspension; an audit log of every admin action.
- In-app notifications from domain events, shown in the reader's language.
- Admin panel for every record; admin actions go through the same services as the site.
- Sinhala and Tamil for every new message.
- Tests: every v2 rule mapped to a test in `docs/rules.md`; Hypothesis properties for the stock; real two-connection
  race tests.

### Added (Phase 1: foundation)

- Django project with accounts (email codes, two-step sign-in for the admin), Unfold admin, design system,
  English/Sinhala/Tamil, light and dark themes, Docker launchers, CI.
