# Changelog

All notable changes to Sharing Excess v3. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow [Semantic Versioning](https://semver.org/). v2 history is in the `v2-final` tag.

## [Unreleased]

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
